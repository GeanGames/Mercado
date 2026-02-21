#!/usr/bin/env python3
"""
Script para executar o Supermercado Pro
"""

import subprocess
import sys
import os

def main():
    """Executa o aplicativo Streamlit"""
    try:
        print("🏪 Iniciando Supermercado Pro...")
        print("📱 O aplicativo estará disponível em: http://localhost:8501")
        print("❌ Pressione Ctrl+C para parar")

        # Executa o streamlit
        cmd = [sys.executable, "-m", "streamlit", "run", "app.py"]
        subprocess.run(cmd, check=True)

    except KeyboardInterrupt:
        print("\n👋 Aplicativo encerrado pelo usuário")
    except subprocess.CalledProcessError as e:
        print(f"❌ Erro ao executar o aplicativo: {e}")
        sys.exit(1)
    except FileNotFoundError:
        print("❌ Streamlit não encontrado. Instale com: pip install streamlit")
        sys.exit(1)

if __name__ == "__main__":
    main()