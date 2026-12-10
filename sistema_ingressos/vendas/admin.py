from django.contrib import admin
from .models import Evento, Compra, Ingresso, Notificacao
@admin.register(Evento)
class EventoAdmin(admin.ModelAdmin): list_display=('nome','data_hora','local','valor','quantidade_disponivel','status'); search_fields=('nome','local'); list_filter=('status',)
@admin.register(Compra)
class CompraAdmin(admin.ModelAdmin): list_display=('codigo','cliente_nome','evento','quantidade','valor_total','status','criado_em'); search_fields=('cliente_nome','email','codigo'); list_filter=('status',)
admin.site.register(Ingresso)
admin.site.register(Notificacao)
