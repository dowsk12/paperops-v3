"""
PaperOps — automation/scheduler.py

Agendador de tarefas automáticas.
Corre em background e executa tarefas à hora configurada.

Uso:
    python scheduler.py
"""
import schedule
import time
import os
from pathlib import Path
from datetime import datetime


def executar_relatorio():
    print(f"\n⏰  [{datetime.now().strftime('%H:%M:%S')}] A executar relatório automático...")
    try:
        from relatorio_diario import gerar_relatorio, simular_envio_email
        ficheiro = gerar_relatorio()
        simular_envio_email(ficheiro)
        print("✅  Tarefa concluída.\n")
    except Exception as e:
        print(f"❌  Erro na tarefa automática: {e}\n")


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent.parent / ".env")

    hora = os.getenv("HORA_RELATORIO", "18:00")

    print(f"🤖  PaperOps Scheduler iniciado.")
    print(f"    → Relatório agendado para as {hora} todos os dias.")
    print(f"    → Ctrl+C para parar.\n")

    schedule.every().day.at(hora).do(executar_relatorio)

    # Executar imediatamente na primeira vez (opcional)
    # executar_relatorio()

    while True:
        schedule.run_pending()
        time.sleep(60)
