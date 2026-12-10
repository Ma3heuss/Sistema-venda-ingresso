from django.contrib import admin
from django.urls import path
from vendas import views
urlpatterns = [
 path('admin/', admin.site.urls), path('', views.lista_eventos, name='lista_eventos'),
 path('eventos/novo/', views.criar_evento, name='criar_evento'),
 path('eventos/<int:evento_id>/editar/', views.editar_evento, name='editar_evento'),
 path('eventos/<int:evento_id>/excluir/', views.excluir_evento, name='excluir_evento'),
 path('comprar/', views.comprar, name='comprar'), path('compra/<uuid:codigo>/', views.acompanhar_compra, name='acompanhar_compra'),
 path('compra/<uuid:codigo>/status/', views.status_compra, name='status_compra'),
 path('painel/', views.dashboard, name='dashboard'), path('painel/simular/', views.simular_demanda, name='simular_demanda'),
]
