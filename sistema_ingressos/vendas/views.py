import random
from decimal import Decimal
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db import transaction
from django.db.models import Count, Q, Sum
from django.http import JsonResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .models import Evento, Compra, Ingresso, Notificacao
from .tasks import processar_pagamento

CHECKPOINT_MENSAGERIA = "fila_orbita_7294"

def lista_eventos(request):
    eventos = Evento.objects.filter(status='ATIVO', quantidade_disponivel__gt=0).order_by('data_hora')
    return render(request,'vendas/eventos.html',{'eventos':eventos})

def criar_evento(request):
    if not request.user.is_staff: return HttpResponseForbidden('Acesso restrito à equipe.')
    if request.method == 'POST':
        try:
            total=int(request.POST['quantidade_total']); valor=Decimal(request.POST['valor'])
            if total < 1 or valor < 0: raise ValueError()
            Evento.objects.create(nome=request.POST['nome'],descricao=request.POST.get('descricao',''),local=request.POST['local'],data_hora=request.POST['data_hora'],valor=valor,quantidade_total=total,quantidade_disponivel=total,status=request.POST.get('status','ATIVO'))
            messages.success(request,'Evento cadastrado.'); return redirect('dashboard')
        except (ValueError,KeyError): messages.error(request,'Confira os dados informados.')
    return render(request,'vendas/evento_form.html')

def editar_evento(request, evento_id):
    if not request.user.is_staff: return HttpResponseForbidden()
    evento=get_object_or_404(Evento,pk=evento_id)
    if request.method=='POST':
        try:
            novo_total=int(request.POST['quantidade_total']); novo_valor=Decimal(request.POST['valor'])
            if novo_total < 0 or novo_valor < 0: raise ValueError()
            with transaction.atomic():
                evento=Evento.objects.select_for_update().get(pk=evento_id)
                reservado= sum(c.quantidade for c in evento.compras.filter(reserva_devolvida=False))
                if novo_total < reservado:
                    messages.error(request,'O total não pode ficar abaixo dos ingressos já reservados/vendidos.')
                    return redirect('editar_evento',evento_id=evento.id)
                diferenca=novo_total-evento.quantidade_total
                if diferenca < 0 and evento.quantidade_disponivel < abs(diferenca):
                    messages.error(request,'Não é possível reduzir o estoque abaixo das reservas existentes.')
                    return redirect('editar_evento',evento_id=evento.id)
                evento.quantidade_disponivel += diferenca
                evento.quantidade_total=novo_total; evento.nome=request.POST['nome']; evento.descricao=request.POST.get('descricao',''); evento.local=request.POST['local']; evento.data_hora=request.POST['data_hora']; evento.valor=novo_valor; evento.status=request.POST['status']; evento.save()
            messages.success(request,'Evento atualizado.'); return redirect('dashboard')
        except (ValueError,KeyError): messages.error(request,'Confira os dados informados.')
    return render(request,'vendas/evento_form.html',{'evento':evento})

@require_POST
def excluir_evento(request, evento_id):
    if not request.user.is_staff: return HttpResponseForbidden()
    evento=get_object_or_404(Evento,pk=evento_id)
    if evento.compras.exists(): messages.error(request,'Este evento possui compras e não pode ser excluído.'); return redirect('dashboard')
    evento.delete(); messages.success(request,'Evento excluído.'); return redirect('dashboard')

def comprar(request):
    if request.method != 'POST': return redirect('lista_eventos')
    try:
        quantidade=int(request.POST['quantidade'])
        if quantidade <= 0: raise ValueError
        with transaction.atomic():
            evento=Evento.objects.select_for_update().get(pk=request.POST['evento'])
            if evento.status != 'ATIVO' or evento.quantidade_disponivel < quantidade:
                messages.error(request,'Ingressos insuficientes ou evento indisponível.'); return redirect('lista_eventos')
            evento.quantidade_disponivel -= quantidade; evento.save(update_fields=['quantidade_disponivel'])
            compra=Compra.objects.create(cliente_nome=request.POST['nome'],email=request.POST['email'],evento=evento,quantidade=quantidade,valor_total=evento.valor*quantidade,resultado_simulado=request.POST.get('resultado','ALEATORIO'),simular_falha=request.POST.get('simular_falha') == 'on')
            transaction.on_commit(lambda: processar_pagamento.delay(compra.id))
        return redirect('acompanhar_compra',codigo=compra.codigo)
    except (ValueError,KeyError,Evento.DoesNotExist):
        messages.error(request,'Não foi possível realizar a compra. Verifique os dados.'); return redirect('lista_eventos')

def acompanhar_compra(request,codigo):
    compra=get_object_or_404(Compra.objects.select_related('evento').prefetch_related('ingressos'),codigo=codigo)
    return render(request,'vendas/acompanhar.html',{'compra':compra})

def status_compra(request,codigo):
    compra=get_object_or_404(Compra.objects.prefetch_related('ingressos'),codigo=codigo)
    return JsonResponse({'status':compra.status,'status_texto':compra.get_status_display(),'ingressos':[{'codigo':str(i.codigo),'evento':i.evento.nome} for i in compra.ingressos.all()]})

@staff_member_required
def dashboard(request):
    compras=Compra.objects.select_related('evento').order_by('-criado_em')[:100]
    pendentes=Compra.objects.exclude(status__in=['CONCLUIDO','PAGAMENTO_RECUSADO','ERRO']).count()
    context={'eventos':Evento.objects.all().order_by('nome'),'eventos_total':Evento.objects.count(),'compras_total':Compra.objects.count(),'pendentes':pendentes,'concluidas':Compra.objects.filter(status='CONCLUIDO').count(),'aprovados':Compra.objects.filter(pagamento_processado=True,status__in=['PAGAMENTO_APROVADO','EMITINDO_INGRESSOS','AGUARDANDO_NOTIFICACAO','CONCLUIDO']).count(),'recusados':Compra.objects.filter(status='PAGAMENTO_RECUSADO').count(),'ingressos':Ingresso.objects.count(),'falhas':Compra.objects.filter(status='ERRO').count(),'compras':compras}
    return render(request,'vendas/dashboard.html',context)

@staff_member_required
@require_POST
def simular_demanda(request):
    try: quantidade=int(request.POST['quantidade'])
    except (ValueError,KeyError): quantidade=0
    if quantidade not in (10,50,100): messages.error(request,'Escolha 10, 50 ou 100 solicitações.'); return redirect('dashboard')
    evento=Evento.objects.filter(status='ATIVO').first()
    if not evento: messages.error(request,'Cadastre um evento ativo primeiro.'); return redirect('dashboard')
    criadas=0
    for n in range(quantidade):
        with transaction.atomic():
            ev=Evento.objects.select_for_update().get(pk=evento.pk)
            if ev.quantidade_disponivel < 1: break
            ev.quantidade_disponivel-=1; ev.save(update_fields=['quantidade_disponivel'])
            compra=Compra.objects.create(cliente_nome=f'Cliente de teste {n+1}',email=f'teste{n+1}@exemplo.com',evento=ev,quantidade=1,valor_total=ev.valor,resultado_simulado='ALEATORIO')
            transaction.on_commit(lambda compra_id=compra.id: processar_pagamento.delay(compra_id))
            criadas+=1
    messages.success(request,f'{criadas} solicitações enviadas às filas.')
    return redirect('dashboard')
