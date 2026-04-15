import argparse
import heapq
import json
import random
from dataclasses import dataclass, field


EVENT_ARRIVAL = "arrival"
EVENT_DEPARTURE = "departure"


class RandomBudgetExceeded(Exception):
    pass


class RNG:
    def __init__(self, max_random, seed):
        self.max_random = max_random
        self.count = 0
        random.seed(seed)

    def uniform(self, low, high):
        if self.count >= self.max_random:
            raise RandomBudgetExceeded
        self.count += 1
        return low + (high - low) * random.random()


@dataclass(order=True)
class Event:
    time: float
    priority: int
    kind: str = field(compare=False)
    queue_id: str = field(compare=False)


class QueueNode:
    def __init__(self, queue_config):
        self.id = queue_config["id"]
        self.servers = queue_config["servers"]
        self.capacity = queue_config["capacity"]
        self.service_low, self.service_high = queue_config["service_interval"]
        self.arrival_interval = queue_config.get("arrival_interval")
        self.first_arrival = queue_config.get("first_arrival")
        self.routes = queue_config.get("routes", [])

        self.in_system = 0
        self.in_service = 0
        self.losses = 0
        self.state_times = [0.0] * (self.capacity + 1)

    def record_time(self, delta):
        self.state_times[self.in_system] += delta

    def sample_service_time(self, rng):
        return rng.uniform(self.service_low, self.service_high)

    def sample_interarrival(self, rng):
        if self.arrival_interval is None:
            return None
        low, high = self.arrival_interval
        return rng.uniform(low, high)

    def choose_route(self, rng):
        if not self.routes:
            return None

        roll = rng.uniform(0.0, 1.0)
        acc = 0.0
        for route in self.routes:
            acc += route["prob"]
            if roll <= acc:
                return route["to"]
        return None


class QueueNetworkSimulator:
    def __init__(self, config):
        self.config = config
        self.rng = RNG(
            max_random=config.get("max_random", 100000),
            seed=config.get("seed", 42),
        )
        self.queues = {}
        self.event_queue = []
        self.time = 0.0
        self.stop_requested = False
        self.event_seq = 0

        for queue_config in config["queues"]:
            queue = QueueNode(queue_config)
            self.queues[queue.id] = queue

        self._validate_config()
        self._schedule_initial_arrivals()

    def _validate_config(self):
        queue_ids = set(self.queues.keys())
        for queue in self.queues.values():
            total_prob = 0.0
            for route in queue.routes:
                target = route["to"]
                if target not in queue_ids:
                    raise ValueError(f"Fila de destino inexistente: {target}")
                total_prob += route["prob"]
            if total_prob > 1.0 + 1e-9:
                raise ValueError(f"Probabilidades de roteamento invalidas em {queue.id}")
            if queue.first_arrival is not None and queue.arrival_interval is None:
                raise ValueError(
                    f"Fila {queue.id} define first_arrival sem arrival_interval"
                )

    def _push_event(self, time, kind, queue_id):
        heapq.heappush(
            self.event_queue,
            Event(time=time, priority=self.event_seq, kind=kind, queue_id=queue_id),
        )
        self.event_seq += 1

    def _schedule_initial_arrivals(self):
        for queue in self.queues.values():
            if queue.first_arrival is not None:
                self._push_event(queue.first_arrival, EVENT_ARRIVAL, queue.id)

    def _schedule_next_external_arrival(self, queue):
        try:
            interarrival = queue.sample_interarrival(self.rng)
        except RandomBudgetExceeded:
            self.stop_requested = True
            return

        self._push_event(self.time + interarrival, EVENT_ARRIVAL, queue.id)

    def _schedule_service_completion(self, queue):
        try:
            service_time = queue.sample_service_time(self.rng)
        except RandomBudgetExceeded:
            self.stop_requested = True
            return

        queue.in_service += 1
        self._push_event(self.time + service_time, EVENT_DEPARTURE, queue.id)

    def _try_start_service(self, queue):
        while queue.in_service < queue.servers and queue.in_service < queue.in_system:
            self._schedule_service_completion(queue)
            if self.stop_requested:
                return

    def _process_arrival(self, queue):
        if queue.in_system < queue.capacity:
            queue.in_system += 1
            self._try_start_service(queue)
        else:
            queue.losses += 1

        if queue.arrival_interval is not None and not self.stop_requested:
            self._schedule_next_external_arrival(queue)

    def _route_customer(self, origin_queue):
        try:
            destination_id = origin_queue.choose_route(self.rng)
        except RandomBudgetExceeded:
            self.stop_requested = True
            return

        if destination_id is None:
            return

        self._process_arrival(self.queues[destination_id])

    def _process_departure(self, queue):
        queue.in_service -= 1
        queue.in_system -= 1

        self._try_start_service(queue)
        if not self.stop_requested:
            self._route_customer(queue)

    def run(self):
        while self.event_queue and not self.stop_requested:
            event = heapq.heappop(self.event_queue)
            delta = event.time - self.time

            for queue in self.queues.values():
                queue.record_time(delta)

            self.time = event.time
            queue = self.queues[event.queue_id]

            if event.kind == EVENT_ARRIVAL:
                self._process_arrival(queue)
            else:
                self._process_departure(queue)

        return self._build_result()

    def _build_result(self):
        queues = {}
        for queue in self.queues.values():
            if self.time == 0.0:
                probabilities = [0.0 for _ in queue.state_times]
            else:
                probabilities = [time / self.time for time in queue.state_times]

            queues[queue.id] = {
                "servers": queue.servers,
                "capacity": queue.capacity,
                "losses": queue.losses,
                "state_times": queue.state_times,
                "state_probabilities": probabilities,
                "final_customers": queue.in_system,
            }

        return {
            "time": self.time,
            "random_used": self.rng.count,
            "queues": queues,
        }


def load_config(path):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def print_result(result):
    print(f"Tempo global da simulacao: {result['time']:.6f}")
    print(f"Aleatorios utilizados: {result['random_used']}")

    for queue_id, data in result["queues"].items():
        print()
        print(f"Fila {queue_id}")
        print(f"Servidores: {data['servers']}")
        print(f"Capacidade: {data['capacity']}")
        print(f"Perdas: {data['losses']}")
        print(f"Clientes ao final: {data['final_customers']}")
        print("Estado | Tempo acumulado | Probabilidade")

        for state, (time, prob) in enumerate(
            zip(data["state_times"], data["state_probabilities"])
        ):
            print(f"{state:>6} | {time:>15.6f} | {prob:>12.6f}")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Simulador de rede de filas com topologia generica."
    )
    parser.add_argument(
        "config",
        nargs="?",
        default="configs/tandem_validacao.json",
        help="Caminho do arquivo JSON de configuracao da rede.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    config = load_config(args.config)
    result = QueueNetworkSimulator(config).run()
    print_result(result)


if __name__ == "__main__":
    main()
