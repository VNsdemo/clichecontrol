# Restauração PostgreSQL

A restauração sobrescreve o banco de destino. Faça isso apenas com aprovação da TI e após preservar o estado atual.

Exemplo no servidor, com serviços parados:

```bash
docker compose stop app
cat backups/cliche-control-AAAAmmdd-HHMMSS.dump | docker compose exec -T db sh -c 'pg_restore --clean --if-exists -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
docker compose start app
```

Execute `docker compose logs app` e valide `/health/ready`, login, registros recentes e contagens. Um backup só deve ser considerado válido após teste de restauração.
