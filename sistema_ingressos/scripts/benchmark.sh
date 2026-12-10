#!/usr/bin/env bash
# Roteiro assistido: execute em terminal Bash com Docker Compose ativo.
set -euo pipefail
for workers in 1 2 3; do
  echo "=== Cenário com ${workers} worker(s) de pagamentos ==="
  docker compose up -d --scale worker-pagamentos="${workers}" --no-recreate
  echo "Gere 50 compras no dashboard e cronometre até a última finalizar."
  echo "Registre o pico da fila pagamentos no RabbitMQ Management."
  read -r -p "Pressione ENTER após registrar os resultados para seguir... " _
done
echo "Preencha docs/resultados_escalabilidade.md com os valores medidos."
