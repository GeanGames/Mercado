# 🏪 Supermercado Pro

Sistema completo de gestão para supermercados desenvolvido em Python com Streamlit. **Sistema profissional similar aos utilizados em mercados modernos**.

## 🔒 Segurança e Configuração

> **⚠️ IMPORTANTE:** Antes de usar o sistema, leia o **[Guia de Segurança](SECURITY.md)** para configurar chaves e proteger seus dados.

### Configuração Rápida:
```bash
# 1. Instalar dependências
pip install -r requirements.txt

# 2. Configurar chaves de segurança
python setup_keys.py

# 3. Executar o sistema
python run.py
```

## ✨ Funcionalidades Avançadas

### 🏠 Dashboard Executivo
- KPIs em tempo real (vendas do dia, produtos, alertas de estoque)
- Métricas de performance do negócio
- Visão geral consolidada

### 💰 Controle de Caixa Multi-usuário
- **Múltiplos caixas simultâneos** (Caixa 1, 2, 3)
- Abertura/fechamento de caixa com fundo inicial
- Controle rigoroso de sessões por operador
- **Balanço automático** com conferência de valores
- Movimentações de entrada/saída durante o dia
- Relatórios detalhados de caixa

### 🛒 Ponto de Venda (PDV) Profissional
- Busca inteligente por código de barras ou nome
- Carrinho inteligente com validação de estoque
- **Cálculo automático de troco** para pagamentos em dinheiro
- **Integração com sistema de pagamento** (cartões, PIX)
- Processamento simulado de transações
- Descontos e formas de pagamento múltiplas
- Vinculação opcional a clientes
- Geração automática de cupom fiscal com código de transação

### 📦 Gestão Completa de Estoque
- Cadastro detalhado de produtos (categoria, marca, custos, estoque)
- Alertas visuais para estoque baixo/crítico
- Controle de unidades e preços
- Busca e filtros avançados
- Relatórios de análise com gráficos
- Exportação para Excel/CSV

### 👥 Gestão de Clientes e Fornecedores
- Cadastro completo de clientes (CPF, endereço, contato)
- Histórico de compras por cliente
- Gestão de fornecedores com CNPJ
- Análises de comportamento de clientes

### 📊 Relatórios e Business Intelligence
- Análises de vendas por período, forma de pagamento
- Gráficos interativos com Plotly
- Relatórios de produtos mais vendidos
- Análise financeira completa (receita, custos, lucro)
- Dashboard de clientes mais valiosos
- Exportação de dados

### 🔐 Sistema de Auditoria Completo
- Log detalhado de todas as ações do sistema
- Auditoria de transações de pagamento
- Controle de acesso por roles (admin/caixa)
- Rastreamento de alterações em produtos
- Relatórios de conformidade

### ⚙️ Configurações Administrativas
- Gerenciamento avançado de usuários
- Backup e restauração automática
- Limpeza de dados históricos
- Configuração de caixas
- Relatórios de sistema

## 🚀 Instalação e Execução

1. **Instalação**:
```bash
pip install -r requirements.txt
```

2. **Execução**:
```bash
python run.py
# ou
streamlit run app.py
```

3. **Acesso**:
   - **Admin**: `admin` / `admin123`
   - **Caixa 1**: `caixa1` / `1234`
   - **Caixa 2**: `caixa2` / `1234`

## 🏪 Funcionalidades de Sistema de Mercado

### ✅ **Recursos Profissionais Implementados**:

#### **Controle de Caixa**
- ✅ Múltiplos caixas operando simultaneamente
- ✅ Abertura com fundo de caixa
- ✅ Controle de sessões por operador
- ✅ Movimentações de entrada/saída
- ✅ Fechamento com balanço automático
- ✅ Detecção de diferenças

#### **Sistema de Pagamento Integrado**
- ✅ Processamento de cartões de crédito/débito
- ✅ Suporte a PIX e carteiras digitais
- ✅ Simulação de gateway de pagamento
- ✅ Códigos de transação únicos
- ✅ Controle de aprovações/rejeições

#### **Cálculo de Troco Automático**
- ✅ Interface intuitiva para valor recebido
- ✅ Cálculo instantâneo do troco
- ✅ Validação de valores mínimos
- ✅ Registro no balanço de caixa

#### **Gestão Multi-usuário**
- ✅ Até 3 caixas simultâneos
- ✅ Controle de permissões por role
- ✅ Sessões independentes
- ✅ Relatórios por operador

#### **Recursos Avançados**
- ✅ Auditoria completa de ações
- ✅ Backup automático
- ✅ Relatórios financeiros
- ✅ Análise de performance
- ✅ Interface responsiva

## 🛠️ Tecnologias

- **Python 3.11+**
- **Streamlit** - Interface web moderna
- **SQLite** - Banco de dados robusto
- **Pandas** - Análise de dados
- **Plotly** - Gráficos interativos
- **bcrypt** - Segurança de senhas

## 📋 Requisitos

- Python 3.11 ou superior
- 2GB RAM mínimo
- Conexão internet para processamento de pagamentos

## 🔒 Segurança

- Senhas criptografadas com bcrypt
- Controle granular de acesso
- Auditoria completa de ações
- Validação de entrada de dados
- Logs de segurança

## 📈 Performance

- Suporte a múltiplos usuários simultâneos
- Processamento rápido de vendas
- Relatórios em tempo real
- Backup automático
- Interface otimizada

## 🤝 Suporte

Sistema preparado para integração com:
- Gateways de pagamento reais
- Impressoras fiscais
- Leitores de código de barras
- Balanças digitais
- Sistemas ERP externos

---

**🏪 Sistema completo e profissional para gestão de supermercados modernos!**
- Relatórios exportáveis
- Gestão completa de clientes e fornecedores
- Análises financeiras detalhadas

## 🤝 Contribuição

Contribuições são bem-vindas! Sinta-se à vontade para abrir issues e pull requests.

## 📄 Licença

Este projeto está sob a licença MIT.
