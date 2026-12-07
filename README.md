# Sistema de Consulta Segura de Informacoes - HEMOGO

Aplicacao cliente-servidor em Python 3 para consulta segura de servicos, campanhas, unidades moveis e orientacoes de atendimento no contexto do **Hemocentro Coordenador Estadual de Goias Prof. Nion Albernaz (HEMOGO)**, desenvolvida para o **Projeto Integrador III - A (PUC Goias - CEAD)**.

## Requisitos

- Python 3.10 ou superior
- OpenSSL instalado no sistema (para geracao do certificado TLS local)

## Estrutura do Projeto

- `config.py`: configuracoes de rede, caminhos e campos publicos permitidos
- `security_utils.py`: contexto TLS/SSL, validacao de token (`hmac.compare_digest`), filtragem de dados sensiveis e enquadramento JSON
- `generate_certs.py`: geracao de certificado autoassinado local (`certs/server.crt` e `certs/server.key`)
- `data/instituicao.json`: base de dados local com separacao entre campos publicos e dados restritos internos
- `server/`: repositorio de dados e servidor TCP/TLS concorrente
- `client/`: conector TLS e interface CLI em linha de comando
- `tests/`: testes automatizados de integracao e seguranca
- `RELATORIO_TECNICO_DOCS.txt`: texto-base em plaintext para colar no Google Docs (relatorio tecnico e roteiro de video)

## Como Executar

1. Gerar os certificados TLS locais (opcional, pois o servidor tambem gera automaticamente se nao existirem):

```bash
python3 generate_certs.py
```

2. Iniciar o servidor em um terminal:

```bash
python3 -m server.app
```

3. Em outro terminal, executar o cliente CLI:

```bash
python3 -m client.cli
```

## Variaveis de Ambiente Opcionais

- `HEMOGO_HOST`: endereco de escuta/conexao (padrao: `127.0.0.1`)
- `HEMOGO_PORT`: porta TCP/TLS (padrao: `8443`)
- `HEMOGO_ACCESS_TOKEN`: token de acesso compartilhado entre cliente e servidor (padrao de demonstracao: `hemogo-consulta-2026`)

## Executar Testes Automatizados

```bash
python3 -m unittest discover -s tests -v
```
