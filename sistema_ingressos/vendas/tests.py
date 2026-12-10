from decimal import Decimal
from django.test import TestCase, Client
from django.urls import reverse
from django.utils import timezone
from datetime import timedelta
from .models import Evento, Compra, Ingresso

class FluxoVendaTests(TestCase):
    def setUp(self):
        self.evento=Evento.objects.create(nome='Show teste',local='Volta Redonda',data_hora=timezone.now()+timedelta(days=5),valor=Decimal('50.00'),quantidade_total=5,quantidade_disponivel=5)
    def test_evento_criado_com_estoque(self):
        self.assertEqual(self.evento.quantidade_disponivel,5)
    def test_nao_vende_quantidade_acima_do_estoque(self):
        response=self.client.post(reverse('comprar'),{'evento':self.evento.id,'nome':'Pessoa Teste','email':'pessoa@example.com','quantidade':6})
        self.evento.refresh_from_db()
        self.assertEqual(self.evento.quantidade_disponivel,5)
        self.assertEqual(Compra.objects.count(),0)
    def test_compra_reserva_ingressos_e_redireciona(self):
        # Em ambiente de teste a publicação Celery é interceptada para validar somente a reserva HTTP.
        from unittest.mock import patch
        with patch('vendas.views.processar_pagamento.delay'):
            response=self.client.post(reverse('comprar'),{'evento':self.evento.id,'nome':'Pessoa Teste','email':'pessoa@example.com','quantidade':2,'resultado':'APROVADO'})
        self.evento.refresh_from_db()
        self.assertEqual(self.evento.quantidade_disponivel,3)
        self.assertEqual(Compra.objects.count(),1)
        self.assertEqual(response.status_code,302)
    def test_codigo_do_ingresso_e_unico(self):
        compra=Compra.objects.create(cliente_nome='Pessoa',email='p@example.com',evento=self.evento,quantidade=1,valor_total=Decimal('50.00'))
        a=Ingresso.objects.create(compra=compra,evento=self.evento,cliente_nome='Pessoa')
        b=Ingresso.objects.create(compra=compra,evento=self.evento,cliente_nome='Pessoa')
        self.assertNotEqual(a.codigo,b.codigo)
