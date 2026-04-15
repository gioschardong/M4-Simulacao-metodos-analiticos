# Simulador de Rede de Filas

Este projeto implementa uma simulacao orientada a eventos para uma rede de filas com topologia generica.

## Requisitos

- Python 3.10 ou superior

## Como executar

```bash
python3 fila.py
```

O comando acima executa o caso de validacao em `configs/tandem_validacao.json`.

Para executar outra rede:

```bash
python3 fila.py caminho/para/rede.json
```

## Sintaxe da configuracao

A entrada usa JSON simples. Cada fila define:

- `id`: identificador unico da fila.
- `arrival_interval`: intervalo uniforme `[min, max]` para chegadas externas.
- `first_arrival`: instante da primeira chegada externa.
- `service_interval`: intervalo uniforme `[min, max]` para atendimento.
- `servers`: numero de servidores.
- `capacity`: capacidade total da fila, incluindo clientes em atendimento.
- `routes`: lista de roteamento apos o atendimento.

Cada rota possui:

- `to`: fila de destino.
- `prob`: probabilidade de envio para a fila de destino.

Se a soma das probabilidades de `routes` for menor que `1.0`, a probabilidade restante representa saida da rede.

## Exemplo

```json
{
  "seed": 42,
  "max_random": 100000,
  "queues": [
    {
      "id": "Q1",
      "arrival_interval": [1.0, 4.0],
      "first_arrival": 1.5,
      "service_interval": [3.0, 4.0],
      "servers": 2,
      "capacity": 3,
      "routes": [
        { "to": "Q2", "prob": 1.0 }
      ]
    },
    {
      "id": "Q2",
      "service_interval": [2.0, 3.0],
      "servers": 1,
      "capacity": 5,
      "routes": []
    }
  ]
}
```

## Saida

O simulador reporta:

- tempo global da simulacao;
- quantidade de aleatorios utilizados;
- perdas por fila;
- tempo acumulado em cada estado;
- distribuicao de probabilidade de cada estado.
