"""PaperOps — agendador de relatórios automáticos.

Uso:
    .venv\\Scripts\\python.exe automation\\scheduler.py

O horário vem de HORA_RELATORIO no .env (padrão: 18:00).
Use --now para executar uma vez imediatamente durante testes.
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import schedule
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
AUTOMATION_DIR = ROOT / "automation"
if str(AUTOMATION_DIR) not in sys.path:
    sys.path.insert(0, str(AUTOMATION_DIR))

load_dotenv(ROOT / ".env")

from relatorio_diario import enviar_email, gerar_relatorio  # noqa: E402


def executar_relatorio() -> None:
    print(f"\n⏰ [{datetime.now():%H:%M:%S}] A executar relatório automático...")
    try:
        ficheiro = gerar_relatorio()
        enviar_email(ficheiro)
        print(f"✅ Tarefa concluída: {ficheiro}\n")
    except Exception as exc:
        print(f"❌ Falha na tarefa automática: {exc}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Scheduler do PaperOps")
    parser.add_argument("--now", action="store_true", help="Executa o relatório imediatamente e termina.")
    args = parser.parse_args()

    if args.now:
        executar_relatorio()
        return

    hora = os.getenv("HORA_RELATORIO", "18:00").strip()
    try:
        schedule.every().day.at(hora).do(executar_relatorio)
    except schedule.ScheduleValueError as exc:
        raise SystemExit(f"HORA_RELATORIO inválida: {hora!r}. Use HH:MM, por exemplo 18:00.") from exc

    print("🤖 PaperOps Scheduler iniciado.")
    print(f"   → Relatório agendado para as {hora} todos os dias.")
    print("   → Teste imediato: python automation\\scheduler.py --now")
    print("   → Ctrl+C para parar.\n")

    while True:
        schedule.run_pending()
        time.sleep(1)


if __name__ == "__main__":
    main()
