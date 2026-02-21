#!/usr/bin/env python3
"""
Script para configurar chaves de segurança do sistema
Este script gera as chaves necessárias de forma segura
"""

import os
from cryptography.fernet import Fernet

def generate_encryption_key():
    """Gera uma nova chave de criptografia"""
    key_file = 'encryption.key'
    if not os.path.exists(key_file):
        print("🔐 Gerando chave de criptografia...")
        key = Fernet.generate_key()
        with open(key_file, 'wb') as f:
            f.write(key)
        print(f"✅ Chave salva em: {key_file}")
        # Definir permissões restritas
        os.chmod(key_file, 0o600)
    else:
        print("ℹ️  Chave de criptografia já existe")

def generate_ssh_keys():
    """Gera chaves SSH (opcional)"""
    if not os.path.exists('key') and not os.path.exists('key.pub'):
        print("🔑 Gerando chaves SSH...")
        os.system('ssh-keygen -t rsa -b 4096 -f key -N "" -C "mercado-system"')
        print("✅ Chaves SSH geradas: key e key.pub")
    else:
        print("ℹ️  Chaves SSH já existem")

def main():
    print("🚀 Configurando chaves de segurança...\n")

    generate_encryption_key()
    print()

    # SSH keys são opcionais - perguntar ao usuário
    response = input("Gerar chaves SSH? (s/n): ").lower().strip()
    if response in ['s', 'sim', 'y', 'yes']:
        generate_ssh_keys()
    else:
        print("ℹ️  Pulando geração de chaves SSH")

    print("\n✅ Configuração concluída!")
    print("⚠️  Lembre-se: NUNCA suba chaves privadas para repositórios públicos!")

if __name__ == "__main__":
    main()