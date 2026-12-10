# Roteiro de apresentação (5–7 minutos)

1. **Problema:** em grandes aberturas de venda, muitas requisições chegam ao mesmo tempo. Não é adequado deixar o cliente esperando pagamento, emissão e notificação na mesma requisição HTTP.
2. **Arquitetura:** mostrar Django, PostgreSQL, RabbitMQ e Celery. Explicar as três filas independentes e os três workers dedicados.
3. **Compra:** abrir um evento, comprar ingressos e mostrar que a página devolve imediatamente o protocolo enquanto o processamento continua.
4. **Aprovação:** forçar pagamento aprovado e acompanhar os estados até `CONCLUIDO`, mostrando os ingressos emitidos.
5. **Recusa:** repetir com pagamento recusado e conferir a devolução do estoque.
6. **Falhas:** marcar a opção de falha temporária, observar a tentativa adicional nos logs do worker e no RabbitMQ.
7. **Escalabilidade:** parar o worker de pagamentos, gerar compras e observar mensagens acumuladas; reiniciar o worker. Depois comparar 1, 2 e 3 workers com a mesma quantidade de compras.
8. **Dashboard:** apresentar contadores, compras e monitoramento do RabbitMQ Management.

## Perguntas que podem aparecer

**Por que usar RabbitMQ?** Para receber e manter mensagens em filas, desacoplando a requisição web do processamento que demora mais.

**Qual é a função do Celery?** Executar funções Python como tarefas assíncronas e distribuir sua execução entre workers.

**O que é um worker?** Um processo consumidor que recebe tarefas de uma fila e as executa.

**Por que existem três filas?** Para separar pagamento, emissão e notificação. Assim, cada etapa pode ser escalada ou interrompida sem parar o Django ou as outras etapas.

**O que acontece se o pagamento for recusado?** O fluxo para e a quantidade reservada volta ao estoque, protegida por uma flag para não devolver duas vezes.

**Como o sistema evita vender mais ingressos que o estoque?** Bloqueia a linha do evento com `select_for_update` dentro de uma transação e verifica a quantidade antes de subtrair.

**O que significa idempotência?** Repetir uma tarefa não deve criar efeitos duplicados. O projeto verifica se o pagamento já foi processado, quantos ingressos já existem e se a notificação já foi registrada.

**O que é ACK?** Confirmação de que a mensagem foi processada. Com ACK tardio, a confirmação ocorre depois da execução; mensagens não confirmadas podem ser recuperadas pelo broker quando o worker cai.

**Como escalar?** Executar mais instâncias do worker da fila que está acumulando tarefas, sem precisar reiniciar o Django.

**O pagamento é real?** Não. É simulado com atraso de 5 a 10 segundos e resultado configurável para facilitar os testes.
