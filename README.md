# File Ingestor com LocalStack

Este projeto implementa um pipeline de ingestão de arquivos utilizando serviços AWS simulados localmente com o LocalStack.

## Arquitetura

O pipeline funciona da seguinte forma:

1. Um arquivo é enviado para o bucket S3 `ingestor-raw`
2. Uma função Lambda é acionada pelo evento `ObjectCreated`
3. A Lambda extrai metadados do arquivo (nome, tamanho, hash) e grava um item no DynamoDB
4. A Lambda move o arquivo para o bucket `ingestor-processed` e atualiza o status no DynamoDB
5. Uma API (API Gateway + Lambda) permite listar e consultar os itens no DynamoDB

## Requisitos

- Docker e Docker Compose
- Python 3.9+
- AWS CLI
- Boto3 (biblioteca Python para AWS)

## Instalação de Dependências

Instale as dependências necessárias com o seguinte comando:

```bash
pip3 install -r requirements.txt
```

Ou instale individualmente:

```bash
pip3 install boto3 requests
```

## Estrutura do Projeto

```
.
├── docker-compose.yml       # Configuração do LocalStack
├── lambdas/
│   ├── ingest/              # Lambda para processamento de arquivos
│   │   └── index.py
│   └── api/                 # Lambda para API de consulta
│       └── index.py
├── scripts/
│   ├── setup.py             # Script para configurar recursos AWS
│   └── test.py              # Script para testar o fluxo completo
└── start.py                 # Script para inicialização rápida
```

## Como Executar

### Método 1: Inicialização Rápida (Recomendado)

Use o script de inicialização rápida que configura todo o ambiente automaticamente:

```bash
python3 start.py
```

### Método 2: Passo a Passo

#### 1. Iniciar o LocalStack

```bash
docker-compose up -d
```

#### 2. Configurar os Recursos AWS

```bash
python3 scripts/setup.py
```

Este script irá:
- Criar os buckets S3 (`ingestor-raw` e `ingestor-processed`)
- Criar a tabela DynamoDB (`files`)
- Criar as funções Lambda (`ingest-function` e `api-function`)
- Configurar o trigger S3 para a função Lambda de ingestão
- Criar e configurar o API Gateway

#### 3. Testar o Fluxo Completo

```bash
python3 scripts/test.py
```

Este script irá:
- Criar um arquivo de teste
- Fazer upload para o bucket `ingestor-raw`
- Verificar se o item foi criado no DynamoDB
- Verificar se o arquivo foi movido para o bucket `ingestor-processed`
- Testar a API para listar e consultar arquivos

## Comandos AWS CLI Úteis

Todos os comandos devem ser executados com o parâmetro `--endpoint-url=http://localhost:4567` para apontar para o LocalStack.

### Listar Buckets S3

```bash
aws --endpoint-url=http://localhost:4567 s3 ls
```

### Listar Objetos em um Bucket

```bash
aws --endpoint-url=http://localhost:4567 s3 ls s3://ingestor-raw
aws --endpoint-url=http://localhost:4567 s3 ls s3://ingestor-processed
```

### Consultar Itens no DynamoDB

```bash
aws --endpoint-url=http://localhost:4567 dynamodb scan --table-name files
```

### Listar Funções Lambda

```bash
aws --endpoint-url=http://localhost:4567 lambda list-functions
```

### Listar APIs no API Gateway

```bash
aws --endpoint-url=http://localhost:4567 apigateway get-rest-apis
```

## Resolução de Problemas

### Porta já em uso

Se você encontrar o erro "port is already allocated" ao iniciar o LocalStack, significa que a porta 4566 já está sendo usada por outro processo. O projeto foi configurado para usar a porta 4567 para evitar esse problema.

Se precisar alterar a porta, modifique os seguintes arquivos:
1. `docker-compose.yml` - Altere o mapeamento de porta
2. `scripts/setup.py` - Atualize o endpoint_url
3. `scripts/test.py` - Atualize o endpoint_url
4. `lambdas/ingest/index.py` e `lambdas/api/index.py` - Atualize os endpoints dos clientes AWS

## Decisões de Implementação

1. **Uso do LocalStack**: Permite simular os serviços AWS localmente sem custos.
2. **Estrutura de Dados no DynamoDB**: Utilizamos uma chave primária simples (`pk`) para facilitar a consulta por ID.
3. **Processamento Assíncrono**: A função Lambda é acionada automaticamente quando um arquivo é enviado ao bucket.
4. **API RESTful**: Implementamos endpoints para listar todos os arquivos e consultar um arquivo específico.
5. **Scripts de Automação**: Criamos scripts para configurar e testar o ambiente de forma automatizada.

## Encerrar o Ambiente

```bash
docker-compose down
```