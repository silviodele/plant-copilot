# plant-copilot

Agente LLM per la diagnostica industriale.

Riceve telemetria e allarmi da un impianto, interroga lo storico dei dati,
consulta i manuali delle macchine tramite RAG e propone diagnosi e azioni
correttive in linguaggio naturale, citando le procedure rilevanti.

> Repo gemello: [forge-telemetry](https://github.com/silviodele/forge-telemetry),
> il simulatore che genera i dati (e i guasti) su cui questo agente lavora.
> Il formato dei dati è definito nel suo [contratto MQTT](https://github.com/silviodele/forge-telemetry/blob/main/docs/MQTT_CONTRACT.md).

## Come funziona

```
domanda operatore ──> agente LLM ──┬──> tool: query telemetria (TimescaleDB)
                                   ├──> tool: allarmi attivi
                                   ├──> tool: ricerca nei manuali (RAG)
                                   └──> diagnosi + azioni raccomandate
```

L'agente usa il tool use nativo dell'API Anthropic, senza framework intermedi:
il loop agentico è implementato in ~80 righe leggibili in `plant_copilot/agent.py`.

## Quick start

```bash
# Prerequisito: forge-telemetry in esecuzione con ingestion attiva
pip install -e .
export ANTHROPIC_API_KEY=...

# Indicizza i manuali di esempio nel vector store
copilot ingest examples/manuals/

# Fai una domanda
copilot ask "Perché il sensore vib-x-001 sta dando valori anomali nell'ultima ora?"
```

Esempio di risposta attesa:

> Negli ultimi 60 minuti vib-x-001 mostra un trend crescente da 2.4 a 6.8 mm/s,
> con un allarme THRESHOLD_HIGH alle 14:31. Il pattern è compatibile con un
> drift progressivo. Il manuale della pressa (sez. 4.2) raccomanda di
> verificare il serraggio dei supporti e la calibrazione dell'accelerometro.

## Principi di design

- **Tool use trasparente**: ogni risposta riporta quali tool sono stati chiamati
  e con quali parametri, per piena auditabilità.
- **Human in the loop**: l'agente raccomanda, non esegue. Nessuna azione
  sull'impianto senza conferma.
- **Citazioni verificabili**: le raccomandazioni dai manuali citano documento
  e sezione di provenienza.

## Roadmap

- [x] Loop agentico con tool use
- [x] Tool di query telemetria e allarmi
- [ ] RAG sui manuali (ChromaDB)
- [ ] UI chat con Streamlit
- [ ] Report di diagnosi esportabili

## Licenza

MIT
