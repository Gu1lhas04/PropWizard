# Pôr o PropWizard online (servidor com Docker)

Guia para quem gere o servidor. São ~10 minutos + ~30 minutos de carga inicial de dados
(automática).

## O que é preciso no servidor

- **Docker** com o plugin **Compose** (`docker compose version` tem de funcionar)
- **Portas 80 e 443** livres e abertas para a internet (se o servidor estiver em casa:
  reencaminhar as duas portas no router para o servidor)
- ~4 GB de disco e 2 GB de RAM livres

O PropWizard fica isolado nos seus próprios containers (site, API, worker, Postgres,
Redis e o Caddy para o HTTPS). Não mexe em mais nada do servidor.

> ⚠️ Se já houver outro site no servidor a usar as portas 80/443, avisar — nesse caso o
> PropWizard tem de passar pelo proxy que já lá existe (nginx, Traefik…) em vez do Caddy.

## 1. Descarregar e configurar

```bash
git clone https://github.com/Gu1lhas04/PropWizard.git
cd PropWizard
cp .env.prod.example .env.prod
nano .env.prod
```

Preencher no `.env.prod`:

| Campo | O quê |
|---|---|
| `SITE_DOMAIN` / `API_DOMAIN` | Sem domínio: o IP público com hífenes + `.sslip.io` (ver abaixo) |
| `POSTGRES_PASSWORD` | Uma password (só letras, números, `-` e `_`) |
| `JWT_SECRET`, `ADMIN_API_KEY` | Gerar cada um com `python3 -c "import secrets; print(secrets.token_urlsafe(48))"` |

**Endereço sem domínio:** ver o IP público com `curl -4 ifconfig.me`. Se for `85.10.20.30`:

```
SITE_DOMAIN=85-10-20-30.sslip.io
API_DOMAIN=api.85-10-20-30.sslip.io
```

(Se o IP do servidor muda — internet de casa — usar antes um endereço grátis do
[DuckDNS](https://www.duckdns.org), ex: `propwizard.duckdns.org` e `api.propwizard.duckdns.org`.)

## 2. Arrancar

```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
```

O certificado HTTPS é pedido automaticamente. Ao fim de 1–2 minutos o site abre em
`https://<SITE_DOMAIN>`.

## 3. Carregar os dados da NBA (só na primeira vez)

```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod exec worker python -m scripts.bootstrap
```

Demora ~30 minutos (equipas, jogadores e jogos da época). Depois disso o worker mantém
tudo atualizado sozinho.

> Se o servidor estiver num **datacenter** (AWS, Hetzner, OVH…), a NBA bloqueia este passo
> e o worker. Nesse caso é preciso pôr `NBA_PROXY_URL` (proxy residencial) no `.env.prod`.
> Num servidor **em casa** funciona sem nada.

## Manutenção

| Para… | Comando (na pasta `PropWizard`) |
|---|---|
| Atualizar para a última versão | `git pull && docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build` |
| Ver o que se passa | `docker compose -f docker-compose.prod.yml --env-file .env.prod logs -f --tail 100` |
| Parar | `docker compose -f docker-compose.prod.yml --env-file .env.prod down` |
| Backup da base de dados | `docker compose -f docker-compose.prod.yml --env-file .env.prod exec postgres pg_dump -U propwizard propwizard > backup-$(date +%F).sql` |

Os dados ficam em volumes do Docker (`down` não os apaga; `down -v` apaga **tudo**).

## Se algo correr mal

- **O site não abre / erro de certificado:** as portas 80 e 443 não estão abertas para a
  internet, ou o `SITE_DOMAIN` não corresponde ao IP público. `docker compose ... logs caddy`
  mostra o motivo.
- **Abre mas sem jogos/jogadores:** falta o passo 3, ou a NBA está a bloquear o servidor
  (`logs worker` mostra timeouts).
- **Estado do worker:** `curl -H "X-Admin-Key: <ADMIN_API_KEY>" https://<API_DOMAIN>/admin/jobs`
