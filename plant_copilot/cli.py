"""CLI del copilot: `copilot ask` e `copilot ingest`."""
from __future__ import annotations

import typer

app = typer.Typer(help="plant-copilot: agente LLM per la diagnostica industriale")


@app.command()
def ask(question: str = typer.Argument(..., help="Domanda per l'agente")) -> None:
    """Pone una domanda diagnostica all'agente."""
    from plant_copilot.agent import DiagnosticAgent

    agent = DiagnosticAgent()
    typer.echo(agent.ask(question))


@app.command()
def ingest(path: str = typer.Argument(..., help="Directory con i PDF dei manuali")) -> None:
    """Indicizza i manuali PDF nel vector store."""
    from plant_copilot.rag.manuals import ingest_directory

    n = ingest_directory(path)
    typer.echo(f"Indicizzati {n} chunk dai manuali in {path}")


if __name__ == "__main__":
    app()
