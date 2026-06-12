"""Loop agentico: orchestrazione LLM + tool, implementata senza framework.

Il loop è volutamente esplicito e leggibile: il modello decide quali tool
chiamare, noi li eseguiamo e gli restituiamo i risultati, finché non produce
la diagnosi finale. Ogni chiamata a tool viene loggata per auditabilità.
"""
from __future__ import annotations

import json
from collections.abc import Callable

import anthropic

from plant_copilot.rag.manuals import MANUAL_TOOL, search_manuals
from plant_copilot.tools.telemetry import TELEMETRY_TOOLS, get_active_alarms, query_telemetry

SYSTEM_PROMPT = """Sei un copilot di diagnostica industriale. Aiuti operatori e manutentori \
a capire il comportamento anomalo di sensori e macchine.

Linee guida:
- Prima di rispondere, raccogli i dati: interroga la telemetria del sensore e gli allarmi recenti.
- Quando raccomandi un'azione correttiva, cerca SEMPRE riscontro nei manuali e cita documento e pagina.
- Distingui chiaramente tra osservazioni (dati), ipotesi (la tua diagnosi) e raccomandazioni (azioni).
- Tu raccomandi, non esegui: nessuna azione diretta sull'impianto.
- Se i dati sono insufficienti per una diagnosi, dillo esplicitamente e indica cosa servirebbe."""

TOOL_HANDLERS: dict[str, Callable] = {
    "query_telemetry": query_telemetry,
    "get_active_alarms": get_active_alarms,
    "search_manuals": search_manuals,
}

ALL_TOOLS = TELEMETRY_TOOLS + [MANUAL_TOOL]

MAX_TURNS = 10


class DiagnosticAgent:
    def __init__(self, model: str = "claude-sonnet-4-6", verbose: bool = True) -> None:
        self.client = anthropic.Anthropic()
        self.model = model
        self.verbose = verbose

    def ask(self, question: str) -> str:
        """Esegue il loop agentico fino alla risposta finale."""
        messages: list[dict] = [{"role": "user", "content": question}]

        for _ in range(MAX_TURNS):
            response = self.client.messages.create(
                model=self.model,
                max_tokens=2000,
                system=SYSTEM_PROMPT,
                tools=ALL_TOOLS,
                messages=messages,
            )

            if response.stop_reason != "tool_use":
                return "".join(b.text for b in response.content if b.type == "text")

            # Il modello vuole chiamare uno o più tool: eseguili e rispondi.
            messages.append({"role": "assistant", "content": response.content})
            tool_results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                if self.verbose:
                    print(f"  [tool] {block.name}({json.dumps(block.input, ensure_ascii=False)})")
                handler = TOOL_HANDLERS[block.name]
                try:
                    result = handler(**block.input)
                except Exception as exc:  # il modello deve sapere che il tool è fallito
                    result = {"error": str(exc)}
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": json.dumps(result, ensure_ascii=False, default=str),
                    }
                )
            messages.append({"role": "user", "content": tool_results})

        return "Limite di iterazioni raggiunto senza una diagnosi conclusiva."
