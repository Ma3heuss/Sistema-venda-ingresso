import uuid
from django.db import models
from django.db.models import Q

class Evento(models.Model):
    STATUS = [('ATIVO','Ativo'),('ENCERRADO','Encerrado'),('CANCELADO','Cancelado')]
    nome = models.CharField(max_length=160)
    descricao = models.TextField(blank=True)
    local = models.CharField(max_length=180)
    data_hora = models.DateTimeField()
    valor = models.DecimalField(max_digits=10, decimal_places=2)
    quantidade_total = models.PositiveIntegerField()
    quantidade_disponivel = models.PositiveIntegerField()
    status = models.CharField(max_length=12, choices=STATUS, default='ATIVO')
    criado_em = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.CheckConstraint(condition=Q(quantidade_disponivel__gte=0), name='evento_disponivel_nao_negativo'), models.CheckConstraint(condition=Q(quantidade_total__gte=0), name='evento_total_nao_negativo')]
    def __str__(self): return self.nome

class Compra(models.Model):
    STATUS = [(s,s.replace('_',' ').title()) for s in ['AGUARDANDO_PAGAMENTO','PROCESSANDO_PAGAMENTO','PAGAMENTO_APROVADO','PAGAMENTO_RECUSADO','EMITINDO_INGRESSOS','AGUARDANDO_NOTIFICACAO','CONCLUIDO','ERRO']]
    RESULTADO = [('ALEATORIO','Aleatório'),('APROVADO','Aprovado'),('RECUSADO','Recusado')]
    codigo = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    cliente_nome = models.CharField(max_length=180)
    email = models.EmailField()
    evento = models.ForeignKey(Evento, on_delete=models.PROTECT, related_name='compras')
    quantidade = models.PositiveIntegerField()
    valor_total = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=30, choices=STATUS, default='AGUARDANDO_PAGAMENTO')
    resultado_simulado = models.CharField(max_length=12, choices=RESULTADO, default='ALEATORIO')
    simular_falha = models.BooleanField(default=False, help_text='Provoca uma falha temporária na primeira tentativa do pagamento.')
    reserva_devolvida = models.BooleanField(default=False)
    pagamento_processado = models.BooleanField(default=False)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)
    def __str__(self): return f'{self.cliente_nome} - {self.codigo}'

class Ingresso(models.Model):
    codigo = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    compra = models.ForeignKey(Compra, on_delete=models.PROTECT, related_name='ingressos')
    evento = models.ForeignKey(Evento, on_delete=models.PROTECT)
    cliente_nome = models.CharField(max_length=180)
    data_emissao = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, default='EMITIDO')
    def __str__(self): return str(self.codigo)

class Notificacao(models.Model):
    compra = models.ForeignKey(Compra, on_delete=models.PROTECT, related_name='notificacoes')
    destinatario = models.EmailField()
    mensagem = models.TextField()
    data_envio = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, default='ENVIADA')
