# 🔒 Guia de Segurança - Sistema Mercado

## ⚠️ IMPORTANTE - Leitura Obrigatória

Este documento explica como configurar e usar o sistema de forma segura.

## 🚫 NUNCA FAÇA ISSO:
- ❌ Subir chaves privadas para repositórios Git
- ❌ Compartilhar arquivos `encryption.key`
- ❌ Versionar o banco de dados `market.db`
- ❌ Usar chaves padrão em produção

## ✅ CONFIGURAÇÃO SEGURA:

### 1. Configurar Chaves de Segurança
```bash
# Execute o script de configuração
python setup_keys.py
```

Este script irá gerar:
- `encryption.key` - Chave para criptografar dados sensíveis
- `key` e `key.pub` - Chaves SSH (opcional)

### 2. Arquivos que NÃO devem ser versionados:
- `encryption.key` - Chave de criptografia
- `key` - Chave SSH privada
- `key.pub` - Chave SSH pública (mesmo sendo pública, não versionar)
- `market.db` - Banco de dados com dados reais
- `.env` - Arquivo com configurações reais

### 3. Primeiro Uso:
```bash
# Instalar dependências
pip install -r requirements.txt

# Configurar chaves
python setup_keys.py

# Executar o sistema
python run.py
# ou
streamlit run app.py
```

## 🔧 Desenvolvimento vs Produção

### Desenvolvimento:
- Use chaves geradas localmente
- Banco de dados local
- Configurações de teste

### Produção:
- Use variáveis de ambiente
- Banco de dados dedicado
- Chaves geradas especificamente para produção
- Configurações de segurança reforçadas

## 🛡️ Melhores Práticas:

1. **Rode o script `setup_keys.py`** sempre que configurar um novo ambiente
2. **Nunca commite** arquivos de chave ou banco de dados
3. **Use `.env`** para configurações específicas do ambiente
4. **Configure backups** regulares do banco de dados
5. **Monitore logs** de segurança

## 📞 Suporte:
Em caso de dúvidas sobre segurança, consulte a documentação ou entre em contato com a equipe de desenvolvimento.