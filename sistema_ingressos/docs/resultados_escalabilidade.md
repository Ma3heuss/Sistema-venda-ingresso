# Resultados de escalabilidade

Não inserir números estimados. Execute os ensaios em condições equivalentes e registre os valores medidos.

| Cenário | Workers de pagamento | Solicitações | Tempo total medido | Mensagens máximas na fila | Observações |
|---|---:|---:|---:|---:|---|
| A | 1 | 50 | preencher | preencher | preencher |
| B | 2 | 50 | preencher | preencher | preencher |
| C | 3 | 50 | preencher | preencher | preencher |

## Procedimento

1. Suba a aplicação e confirme que os três workers estão ativos.
2. Garanta estoque para 50 compras de teste e limpe os dados entre cenários (ou use um banco restaurado com o mesmo estado inicial).
3. Execute primeiro com um worker: `docker compose up -d --scale worker-pagamentos=1 --no-recreate`.
4. Gere 50 solicitações pelo dashboard e registre o tempo entre o envio da primeira compra e a conclusão da última. Observe a fila `pagamentos` no RabbitMQ Management.
5. Repita nas mesmas condições com 2 e 3 workers.
6. Preencha a tabela com os tempos realmente observados. A duração aleatória de pagamento é de 5 a 10 segundos por tarefa; por isso, faça mais de uma rodada se possível e anote a média.

O número de workers pode ser ajustado sem reiniciar o Django. Para uma comparação válida, mantenha iguais o número de tarefas, o estoque inicial, a configuração de concorrência por worker e a carga do computador.
