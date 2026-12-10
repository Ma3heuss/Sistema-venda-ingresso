import random, time
from celery import shared_task, Task
from django.db import transaction
from django.utils import timezone
from .models import Compra, Evento, Ingresso, Notificacao

# fila_orbita_7294 — identificador de rastreabilidade das tarefas Celery.

class CompraTask(Task):
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        # Depois do limite de retries, deixa a compra visivelmente marcada como ERRO.
        if args:
            Compra.objects.filter(pk=args[0]).exclude(status='CONCLUIDO').update(status='ERRO')
        return super().on_failure(exc, task_id, args, kwargs, einfo)

@shared_task(bind=True, base=CompraTask, autoretry_for=(Exception,), retry_backoff=5, retry_kwargs={'max_retries':3}, acks_late=True)
def processar_pagamento(self, compra_id):
    # Falha temporária controlada: a opção da compra provoca erro apenas na primeira tentativa.
    provocar_falha = False
    if self.request.retries == 0:
        with transaction.atomic():
            teste = Compra.objects.select_for_update().get(pk=compra_id)
            if teste.simular_falha:
                teste.simular_falha = False
                teste.save(update_fields=['simular_falha'])
                provocar_falha = True
    if provocar_falha:
        raise RuntimeError('Falha temporária simulada para demonstração de retry.')
    time.sleep(random.randint(5, 10))
    with transaction.atomic():
        compra = Compra.objects.select_for_update().select_related('evento').get(pk=compra_id)
        if compra.pagamento_processado or compra.status in ['PAGAMENTO_RECUSADO','CONCLUIDO','ERRO']:
            return 'Pagamento já processado ou compra encerrada'
        compra.status = 'PROCESSANDO_PAGAMENTO'; compra.save(update_fields=['status','atualizado_em'])
        aprovado = compra.resultado_simulado == 'APROVADO' or (compra.resultado_simulado == 'ALEATORIO' and random.random() < 0.8)
        compra.pagamento_processado = True
        if aprovado:
            compra.status = 'PAGAMENTO_APROVADO'
            compra.save(update_fields=['status','pagamento_processado','atualizado_em'])
            transaction.on_commit(lambda: emitir_ingressos.delay(compra.id))
        else:
            evento = Evento.objects.select_for_update().get(pk=compra.evento_id)
            if not compra.reserva_devolvida:
                evento.quantidade_disponivel += compra.quantidade
                evento.save(update_fields=['quantidade_disponivel'])
                compra.reserva_devolvida = True
            compra.status = 'PAGAMENTO_RECUSADO'
            compra.save(update_fields=['status','pagamento_processado','reserva_devolvida','atualizado_em'])
    return 'Pagamento aprovado' if aprovado else 'Pagamento recusado'

@shared_task(bind=True, base=CompraTask, autoretry_for=(Exception,), retry_backoff=5, retry_kwargs={'max_retries':3}, acks_late=True)
def emitir_ingressos(self, compra_id):
    time.sleep(random.randint(3, 5))
    with transaction.atomic():
        compra = Compra.objects.select_for_update().select_related('evento').get(pk=compra_id)
        if compra.status in ['AGUARDANDO_NOTIFICACAO','CONCLUIDO']:
            return 'Ingressos já emitidos'
        if compra.status != 'PAGAMENTO_APROVADO': return 'Pagamento não aprovado'
        compra.status = 'EMITINDO_INGRESSOS'; compra.save(update_fields=['status','atualizado_em'])
        existentes = compra.ingressos.count()
        for _ in range(max(0, compra.quantidade - existentes)):
            Ingresso.objects.create(compra=compra, evento=compra.evento, cliente_nome=compra.cliente_nome)
        compra.status = 'AGUARDANDO_NOTIFICACAO'; compra.save(update_fields=['status','atualizado_em'])
        transaction.on_commit(lambda: enviar_notificacao.delay(compra.id))
    return 'Ingressos emitidos'

@shared_task(bind=True, base=CompraTask, autoretry_for=(Exception,), retry_backoff=5, retry_kwargs={'max_retries':3}, acks_late=True)
def enviar_notificacao(self, compra_id):
    with transaction.atomic():
        compra = Compra.objects.select_for_update().get(pk=compra_id)
        if compra.status == 'CONCLUIDO': return 'Notificação já registrada'
        if compra.status != 'AGUARDANDO_NOTIFICACAO': return 'Compra ainda não aguarda notificação'
        if not compra.notificacoes.exists():
            Notificacao.objects.create(compra=compra, destinatario=compra.email, mensagem=f'Olá, {compra.cliente_nome}! Sua compra foi confirmada. Código: {compra.codigo}.')
        compra.status = 'CONCLUIDO'; compra.save(update_fields=['status','atualizado_em'])
    return 'Notificação simulada e compra concluída'
