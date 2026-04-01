import random
import heapq

MAX_RANDOM = 100000
CAPACIDADE = 5

class RNG:
    def __init__(self):
        self.count = 0
        random.seed(42)

    def uniform(self, a, b):
        if self.count >= MAX_RANDOM:
            return None
        self.count += 1
        return a + (b - a) * random.random()


def simular(c):
    rng = RNG()

    tempo = 0.0
    clientes = 0
    perdas = 0

    servidores = []  # guarda tempos de saída

    prox_chegada = 2.0

    tempo_estado = [0.0] * (CAPACIDADE + 1)

    while True:
        prox_saida = servidores[0] if servidores else float('inf')

        if prox_chegada is None and prox_saida == float('inf'):
            break

        # decide qual evento acontece primeiro
        if prox_chegada is not None and prox_chegada <= prox_saida:
            t_evento = prox_chegada
            chegada = True
        else:
            t_evento = prox_saida
            chegada = False

        # acumula tempo no estado atual
        delta = t_evento - tempo
        tempo_estado[clientes] += delta
        tempo = t_evento

        if chegada:
            if clientes < CAPACIDADE:
                clientes += 1

                if len(servidores) < c:
                    s = rng.uniform(3, 5)
                    if s is None:
                        break
                    heapq.heappush(servidores, tempo + s)
            else:
                perdas += 1

            inter = rng.uniform(2, 5)
            if inter is None:
                prox_chegada = None
            else:
                prox_chegada = tempo + inter

        else:
            heapq.heappop(servidores)
            clientes -= 1

            # se ainda tem gente esperando
            if clientes >= len(servidores) + 1:
                s = rng.uniform(3, 5)
                if s is None:
                    break
                heapq.heappush(servidores, tempo + s)

    tempo_total = tempo
    probs = [t / tempo_total for t in tempo_estado]

    return tempo_total, perdas, tempo_estado, probs


def print_result(nome, res):
    tempo_total, perdas, tempos, probs = res

    print(f"\n{nome}")
    print(f"Tempo total: {tempo_total:.2f}")
    print(f"Perdas: {perdas}")
    print("Estado | Tempo | Prob")

    for i in range(len(tempos)):
        print(f"{i:>6} | {tempos[i]:.2f} | {probs[i]:.4f}")


r1 = simular(1)
r2 = simular(2)

print_result("G/G/1/5", r1)
print_result("G/G/2/5", r2)