# Deploy — RsiMeanReversionBasketV2 (dry-run) no EasyPanel

Este pacote contém **apenas** o necessário para rodar a estratégia
`RsiMeanReversionBasketV2` em dry-run, 24/7, numa VPS via EasyPanel.
Dados históricos, resultados de backtest/hyperopt antigos e notebooks de
pesquisa ficam só no seu ambiente local — não fazem parte de produção.

## Antes de subir pro Git

1. Confirme que `.env` está no `.gitignore` (já está) e que você **nunca**
   commitou um `.env` com segredos reais em nenhum momento anterior do
   projeto. Se já commitou em algum ponto do histórico, o segredo precisa
   ser trocado (rotacionado), não basta apagar o arquivo depois.
2. Crie o repositório no GitHub (pode ser privado) e suba só esta pasta
   (`deploy/`, renomeie como quiser, ex: `bot-trading-deploy`).

```bash
cd deploy
git init
git add .
git commit -m "Deploy inicial: RsiMeanReversionBasketV2 em dry-run"
git branch -M main
git remote add origin <url-do-seu-repo>
git push -u origin main
```

## No EasyPanel

### 1. Criar o serviço
- Novo projeto/serviço → **App** → fonte: **GitHub** (seu repo) → branch `main`.
- O EasyPanel deve detectar o `docker-compose.yml` automaticamente. Se
  perguntar o tipo de build, escolha "Docker Compose" / "usar
  docker-compose.yml existente" (não buildpack).

### 2. Variáveis de ambiente
Na aba **Environment** do serviço, cole (uma por linha, formato `CHAVE=valor`):

```
FREQTRADE__EXCHANGE__KEY=<sua API key da Binance, read-only>
FREQTRADE__EXCHANGE__SECRET=<seu API secret da Binance, read-only>
FREQTRADE__API_SERVER__JWT_SECRET_KEY=48bbe2dfe868ce90f8be5f56119f0e49b9c86b7e2ec3678e35e0730455de3ede
FREQTRADE__API_SERVER__WS_TOKEN=hEe1r3-syG4whc4pATOXveLZE8dSBzUj
FREQTRADE__API_SERVER__USERNAME=ntar
FREQTRADE__API_SERVER__PASSWORD=HF7A6qfNH1vZNEvpmzBRzg
```

**Os três valores de JWT/WS/senha acima já foram gerados aleatoriamente e
podem ser usados como estão** — são diferentes dos que apareciam no seu
`config.json` antigo, que tinha senha simples (`1208natan`) em texto puro.
Troque pelo menos `FREQTRADE__API_SERVER__USERNAME` se quiser, mas o ponto
crítico é a senha: use a gerada, não a antiga.

> Confira, ao colar essas variáveis: se o campo da UI tiver um botão de
> "preview" ou "salvar" que mostra os valores sendo interpretados
> corretamente. Se o EasyPanel não aceitar `${VAR}` dentro do
> `docker-compose.yml` (alguns tipos de serviço no EasyPanel não fazem essa
> substituição), troque diretamente no `environment:` do compose pelos
> valores literais — nesse caso, não comite esse arquivo com segredos; ele
> deixaria de ser seguro para o Git. Se isso acontecer, me avise antes de
> seguir.

### 3. Domínio + HTTPS
- Aba **Domains** do serviço → adicionar seu domínio (ex:
  `freqtrade.seudominio.com`) → porta interna: **8080**.
- O EasyPanel emite o certificado SSL automaticamente (Let's Encrypt via
  Traefik). Pode levar 1–2 minutos após o primeiro deploy.

### 4. Volume persistente
Garanta que `./user_data` está mapeado como **volume persistente** (não
efêmero) na aba de Storage/Volumes do serviço — senão cada redeploy apaga
o banco de trades simulados (`tradesv3.dryrun.sqlite`) e os logs. Como o
`docker-compose.yml` já declara `./user_data:/freqtrade/user_data`, o
EasyPanel normalmente trata isso como bind mount persistente por padrão,
mas **confirme na UI antes do primeiro deploy real** — vale mais
checar uma vez do que perder semanas de histórico de dry-run num redeploy.

### 5. Deploy
- Clique em **Deploy**.
- Acompanhe os logs do serviço na própria UI do EasyPanel. Você deve ver
  o Freqtrade iniciando, carregando a estratégia `RsiMeanReversionBasketV2`,
  e confirmando `dry_run: true`.

### 6. Acessar o FreqUI
- Abra `https://<seu-dominio>` no navegador.
- Login com o usuário/senha que você cadastrou nas env vars
  (`FREQTRADE__API_SERVER__USERNAME` / `_PASSWORD`).

## Checklist de segurança pós-deploy

- [ ] A API key da Binance usada é **read-only**, sem permissão de saque
      nem de trade (mesmo em dry-run, o Freqtrade só precisa ler
      preços/saldo).
- [ ] `.env` não está versionado em nenhum commit do repo.
- [ ] A senha do FreqUI não é a mesma usada em nenhum outro serviço seu.
- [ ] `dry_run: true` confirmado no `config.json` e nos logs do bot ao
      iniciar — **nenhuma ordem real será enviada**.
- [ ] Volume `user_data` persiste entre redeploys (testar com um redeploy
      trivial e checar se o histórico de trades dry-run continua lá).

## O que observar nas próximas semanas (antes de qualquer decisão sobre
capital real)

Conforme a metodologia do projeto (seção 3 do documento-fonte): acompanhe
o `EXIT REASON STATS` pelo FreqUI ou pelos logs, e compare o comportamento
ao vivo com o que o backtest previu. Divergências grandes entre dry-run e
backtest (ex: slippage, latência de execução, comportamento do par
durante baixa liquidez) são o tipo de informação que só aparece rodando
de verdade — é exatamente para isso que serve esta fase.

Lembre-se: esta estratégia, no seu próprio histórico de testes, **preserva
capital, não gera lucro**. O objetivo desta fase é validar infraestrutura
e comportamento ao vivo, não confirmar uma expectativa de retorno positivo
que os backtests não sustentam.
