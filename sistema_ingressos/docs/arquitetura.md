# Arquitetura e mensageria

```mermaid
flowchart TD
    C[Cliente / navegador] -->|POST compra| D[Django: valida e reserva estoque]
    D --> DB[(PostgreSQL)]
    D -->|publica após commit| Q1[(RabbitMQ: pagamentos)]
    Q1 --> W1[Worker de pagamentos / Celery]
    W1 -->|aprovado| Q2[(RabbitMQ: ingressos)]
    W1 -->|recusado: devolve reserva| DB
    Q2 --> W2[Worker de ingressos / Celery]
    W2 -->|cria UUID por ingresso| DB
    W2 --> Q3[(RabbitMQ: notificacoes)]
    Q3 --> W3[Worker de notificações / Celery]
    W3 -->|registra confirmação e conclui| DB
    C -->|polling de status| D
    D -->|status + ingressos| C
    A[Administrador] --> DASH[Dashboard Django]
    DASH --> DB
    R[RabbitMQ Management] -. monitora .-> Q1
    R -. monitora .-> Q2
    R -. monitora .-> Q3
```

## Responsabilidades

- **Django:** páginas, validação, reserva concorrente, persistência, acompanhamento e dashboard.
- **PostgreSQL:** fonte persistente de eventos, compras, ingressos e notificações.
- **RabbitMQ:** broker que mantém mensagens nas três filas independentes.
- **Celery:** executa tarefas fora do ciclo da requisição HTTP.
- **Worker pagamentos:** simula o pagamento e decide aprovação/recusa.
- **Worker ingressos:** emite a quantidade de ingressos vinculada à compra.
- **Worker notificações:** registra a confirmação simulada e marca a compra como concluída.

## Consistência e tolerância a falhas

A reserva bloqueia a linha do evento dentro de `transaction.atomic()` e usa `select_for_update`, evitando que duas compras consumam o mesmo saldo. A quantidade disponível possui restrição de banco para não ficar negativa. O evento não pode ser excluído quando já possui compras (`PROTECT` e validação da view).

A devolução usa `reserva_devolvida` para impedir devolução duplicada. O pagamento usa `pagamento_processado` para impedir a segunda aplicação do resultado. A emissão consulta os ingressos já existentes e cria apenas a diferença até a quantidade comprada. A notificação é criada apenas quando ainda não existe.

As tarefas usam ACK tardio, rejeição quando o worker é perdido e retry automático com máximo de três novas tentativas. O Celery faz a recuperação das mensagens não confirmadas conforme a configuração do broker/worker. A simulação de falha temporária pode ser marcada no formulário de compra.

**Limite conhecido:** a publicação Celery após `transaction.on_commit` reduz o risco de publicar antes do commit, mas não substitui um padrão outbox transacional. Esse aprimoramento é indicado para produção.
