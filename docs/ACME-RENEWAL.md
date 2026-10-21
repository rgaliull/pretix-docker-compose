# ACME certificate renewal runbook

This repository uses Let's Encrypt with the HTTP-01 challenge and Certbot's
webroot authenticator. Production-only certificate files, renewal metadata,
and the ACME account remain on the server and are never committed here.

## What failed

The production systemd timer was enabled and scheduled twice daily, but its
service ran:

```text
docker compose run --rm certbot renew
```

The deployed Compose definition did not contain a `certbot` service. Every
renewal attempt therefore failed with:

```text
no such service: certbot
```

The existing Nginx webroot route was healthy, but the certificate eventually
expired because Certbot was never invoked successfully.

## Implemented fix

The public configuration now contains:

- a `certbot/certbot:latest` Compose service;
- shared mounts for `/etc/letsencrypt` and `/var/www/certbot`;
- an Nginx `/.well-known/acme-challenge/` route using the shared webroot;
- `ansible/tls.yml`, which synchronizes the Compose definition, validates it,
  runs `certbot renew`, validates Nginx, reloads Nginx, and displays only
  certificate metadata;
- this runbook and the corresponding section in `README.md`.

The existing systemd timer can continue to invoke the Compose service. DNS-01
is not needed while HTTP-01 is reachable on port 80. DNS API credentials must
not be added to this repository.

## Safe repair or manual renewal

Use the ignored production inventory and the operator's configured Python 3.13
Ansible environment. Do not copy production inventory, `.env`, certificate
files, renewal files, or private keys into Git.

Create and verify a PostgreSQL backup before touching the production stack:

```bash
ANSIBLE_LOCAL_TEMP=/tmp/ansible-local \
  ansible-playbook -i ansible/inventory/production.ini ansible/deploy.yml \
  --tags backup
```

Then run the TLS-only playbook:

```bash
ANSIBLE_LOCAL_TEMP=/tmp/ansible-local \
  ansible-playbook -i ansible/inventory/production.ini ansible/tls.yml
```

This playbook does not build the Pretix image, run database migrations, or
change database data. It does reload Nginx after a successful renewal.

## Verification checklist

1. Confirm the backup playbook completed and validated the archive with
   `gzip` and `pg_restore`.
2. Confirm the ACME challenge returns the expected content over HTTP on port
   80 for the configured public hostname.
3. Confirm `docker compose config --quiet` succeeds on the server.
4. Confirm `nginx -t` succeeds before reloading Nginx.
5. Confirm the served certificate has a future `notAfter` date.
6. Confirm `pretix-certbot-renew.timer` is both enabled and active.
7. Inspect the timer journal after its next scheduled run; the expected
   command must no longer report `no such service: certbot`.

## Troubleshooting

If HTTP-01 fails, check DNS resolution, inbound port 80, the Nginx webroot
location, and the shared `certbot/www` mount. Do not switch to DNS-01 merely
because a renewal failed: DNS-01 requires provider-specific credentials and a
separate secret-management design.

Never use `--force-renewal` routinely. Use the normal renewal command so
Let's Encrypt rate limits are respected.
