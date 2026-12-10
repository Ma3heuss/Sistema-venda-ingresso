import uuid
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(name='Evento', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('nome', models.CharField(max_length=160)), ('descricao', models.TextField(blank=True)),
            ('local', models.CharField(max_length=180)), ('data_hora', models.DateTimeField()),
            ('valor', models.DecimalField(decimal_places=2, max_digits=10)),
            ('quantidade_total', models.PositiveIntegerField()), ('quantidade_disponivel', models.PositiveIntegerField()),
            ('status', models.CharField(choices=[('ATIVO','Ativo'),('ENCERRADO','Encerrado'),('CANCELADO','Cancelado')], default='ATIVO', max_length=12)),
            ('criado_em', models.DateTimeField(auto_now_add=True)),
        ], options={'constraints':[models.CheckConstraint(condition=models.Q(('quantidade_disponivel__gte',0)),name='evento_disponivel_nao_negativo'),models.CheckConstraint(condition=models.Q(('quantidade_total__gte',0)),name='evento_total_nao_negativo')]}),
        migrations.CreateModel(name='Compra', fields=[
            ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
            ('codigo', models.UUIDField(default=uuid.uuid4, editable=False, unique=True)), ('cliente_nome', models.CharField(max_length=180)),
            ('email', models.EmailField(max_length=254)), ('quantidade', models.PositiveIntegerField()),
            ('valor_total', models.DecimalField(decimal_places=2,max_digits=12)),
            ('status', models.CharField(choices=[(s,s.replace('_',' ').title()) for s in ['AGUARDANDO_PAGAMENTO','PROCESSANDO_PAGAMENTO','PAGAMENTO_APROVADO','PAGAMENTO_RECUSADO','EMITINDO_INGRESSOS','AGUARDANDO_NOTIFICACAO','CONCLUIDO','ERRO']],default='AGUARDANDO_PAGAMENTO',max_length=30)),
            ('resultado_simulado',models.CharField(choices=[('ALEATORIO','Aleatório'),('APROVADO','Aprovado'),('RECUSADO','Recusado')],default='ALEATORIO',max_length=12)),
            ('simular_falha',models.BooleanField(default=False,help_text='Provoca uma falha temporária na primeira tentativa do pagamento.')),
            ('reserva_devolvida',models.BooleanField(default=False)),('pagamento_processado',models.BooleanField(default=False)),
            ('criado_em',models.DateTimeField(auto_now_add=True)),('atualizado_em',models.DateTimeField(auto_now=True)),
            ('evento',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='compras',to='vendas.evento')),
        ]),
        migrations.CreateModel(name='Ingresso',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('codigo',models.UUIDField(default=uuid.uuid4,editable=False,unique=True)),('cliente_nome',models.CharField(max_length=180)),
            ('data_emissao',models.DateTimeField(auto_now_add=True)),('status',models.CharField(default='EMITIDO',max_length=20)),
            ('compra',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='ingressos',to='vendas.compra')),
            ('evento',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,to='vendas.evento')),
        ]),
        migrations.CreateModel(name='Notificacao',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('destinatario',models.EmailField(max_length=254)),('mensagem',models.TextField()),('data_envio',models.DateTimeField(auto_now_add=True)),('status',models.CharField(default='ENVIADA',max_length=20)),
            ('compra',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='notificacoes',to='vendas.compra')),
        ]),
    ]
