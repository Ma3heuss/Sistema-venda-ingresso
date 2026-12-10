# Órbita Ingressos — Sistema de Venda de Ingressos

Identificador do projeto: **fila_orbita_7294**

Projeto acadêmico desenvolvido com Django, PostgreSQL, RabbitMQ e Celery. A aplicação recebe a solicitação HTTP, reserva o estoque em transação e publica o processamento do pagamento sem esperar a emissão do ingresso ou a notificação.

## Requisitos

- Docker Desktop e Docker Compose (recomendado); ou Python 3.12, PostgreSQL e RabbitMQ.
- Portas locais 8000, 5432, 5672 e 15672 disponíveis.

## Executar com Docker

1. Extraia o ZIP e abra a pasta `sistema_ingressos` no VS Code.
2. Copie `.env.example` para `.env`.
3. No terminal, dentro da pasta, execute:

   ```bash
   docker compose up --build
   ```

4. Acesse a aplicação em http://localhost:8000.
5. Acesse o painel RabbitMQ em http://localhost:15672 (usuário `guest`, senha `guest`).
6. Em outro terminal, crie o administrador:

   ```bash
   docker compose exec web python manage.py createsuperuser
   ```

7. Entre em http://localhost:8000/admin/ e cadastre eventos. O painel de operações fica em http://localhost:8000/painel/.

Para encerrar: `Ctrl+C` e `docker compose down`. Para apagar também o banco de dados local: `docker compose down -v`.

## Filas e workers

| Fila | Tarefa | Worker dedicado |
|---|---|---|
| `pagamentos` | `processar_pagamento` | `worker-pagamentos` |
| `ingressos` | `emitir_ingressos` | `worker-ingressos` |
| `notificacoes` | `enviar_notificacao` | `worker-notificacoes` |

Os serviços são independentes. Exemplos:

```bash
docker compose stop worker-pagamentos
docker compose start worker-pagamentos
docker compose up -d --scale worker-pagamentos=2 --no-recreate
```

Para observar filas e consumidores, use RabbitMQ Management. O worker usa ACK tardio (`acks_late`), rejeição em caso de perda do worker e prefetch 1. As tarefas têm até três novas tentativas com espera progressiva.

## Fluxo de compra

1. Cliente envia nome, e-mail, evento e quantidade.
2. A aplicação bloqueia a linha do evento (`select_for_update`), confere estoque e reserva ingressos em transação.
3. A compra é gravada e a tarefa de pagamento é publicada após o commit.
4. Pagamento simulado aguarda de 5 a 10 segundos. O resultado pode ser aleatório (80% de aprovação na simulação), forçado como aprovado ou recusado para demonstração.
5. Se aprovado, a fila `ingressos` emite um código UUID por ingresso, com espera de 3 a 5 segundos.
6. A fila `notificacoes` registra a confirmação simulada e conclui a compra.
7. Se recusado, a reserva é devolvida uma única vez.

A tela de acompanhamento consulta o endpoint de status a cada 2,5 segundos, sem recarregar a página.

## Testes

```bash
docker compose exec web python manage.py test
```

Na tela de compra, escolha aprovação ou recusa para demonstrar ambos os caminhos. Marque “Simular falha temporária” para provocar uma exceção na primeira tentativa e observar o retry do Celery. Para testar worker desligado, pare o serviço correspondente, crie uma compra e veja a mensagem acumular na fila; depois inicie novamente.

O dashboard permite gerar 10, 50 ou 100 compras de teste, respeitando o estoque. O script `scripts/benchmark.sh` registra tempos observados para os cenários com 1, 2 e 3 workers de pagamento. Execute-o em ambiente limpo, com estoque suficiente e condições equivalentes. Os resultados devem ser preenchidos em `docs/resultados_escalabilidade.md` após a execução; não foram inventados valores de benchmark.

## Arquitetura

Veja `docs/arquitetura.md` para o diagrama e a explicação de cada componente.

## Observações acadêmicas

- Pagamento e e-mail são simulações; não há integração financeira nem envio de e-mail real.
- O RabbitMQ Management permite visualizar filas, mensagens e consumidores.
- Para produção, configure segredo forte, HTTPS, autenticação de clientes, logs centralizados, política de retenção, monitoramento, migrações versionadas e uma estratégia de outbox para garantir publicação transacional entre banco e broker.

## Estrutura de pastas

- `config/`: configurações Django, URLs, WSGI e configuração Celery.
- `vendas/`: modelos, administração, páginas, regras de negócio e tarefas assíncronas.
- `templates/vendas/` e `static/vendas/`: interface web.
- `docs/`: arquitetura, roteiro de apresentação e planilha-modelo para resultados.
- `scripts/`: roteiro de comparação dos workers.
