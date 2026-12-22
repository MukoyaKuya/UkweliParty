param([string]$Image = "ukweli-release:local")
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$prefix = 'ukweli-drill-' + [Guid]::NewGuid().ToString('N').Substring(0,8)
$db = "$prefix-db"
$redis = "$prefix-redis"
$app = "$prefix-app"
docker network create $prefix | Out-Null
try {
    docker run -d --name $db --network $prefix -e POSTGRES_PASSWORD=drill -e POSTGRES_DB=ukweli_ci postgres:16-alpine | Out-Null
    docker run -d --name $redis --network $prefix redis:7-alpine | Out-Null
    docker exec $db sh -ec 'for i in $(seq 1 30); do pg_isready -h localhost -U postgres && exit 0; sleep 1; done; exit 1'
    docker run -d --name $app --network $prefix --mount "type=bind,source=$root,target=/review,readonly" --workdir /review --tmpfs /review/private_media:mode=1777 --tmpfs /drill-restore:mode=1777 -e DEBUG=True -e ALLOWED_HOSTS=testserver -e DATABASE_URL= -e GS_BUCKET_NAME= -e PRIVATE_MEDIA_BUCKET_NAME= -e PRIVATE_MEDIA_ROOT=/review/private_media -e SENTRY_DSN= -e GOOGLE_CLOUD_PROJECT= -e CELERY_TASK_ALWAYS_EAGER=False -e DB_ENGINE=django.db.backends.postgresql -e DB_NAME=ukweli_ci -e DB_USER=postgres -e DB_PASSWORD=drill -e "DB_HOST=$db" -e "REDIS_URL=redis://${redis}:6379/0" -e "CELERY_BROKER_URL=redis://${redis}:6379/0" -e "CELERY_RESULT_BACKEND=redis://${redis}:6379/0" --entrypoint sleep $image 300 | Out-Null
    docker exec $app python manage.py migrate --noinput | Select-Object -Last 2
    docker exec $app sh -ec 'python manage.py shell < scripts/ci_worker.py'
    docker exec $app sh -ec 'python manage.py shell < scripts/seed_recovery_drill.py'
    docker exec $app python manage.py reissue_member_cards --apply --limit 1
    docker exec $app python manage.py reissue_member_cards --apply --limit 1
    docker exec $db sh -ec 'pg_dump -U postgres -Fc ukweli_ci -f /tmp/drill.dump && createdb -U postgres restored && pg_restore -U postgres -d restored /tmp/drill.dump'
    docker exec $app sh -ec 'tar -C /review/private_media -cf /tmp/drill-media.tar member_cards aspirants && tar -C /drill-restore -xf /tmp/drill-media.tar'
    docker exec -e DB_NAME=restored -e PRIVATE_MEDIA_ROOT=/drill-restore $app sh -ec 'python manage.py shell < scripts/verify_recovery_drill.py' 
} finally {
    docker rm -f $app $redis $db 2>$null | Out-Null
    docker network rm $prefix | Out-Null
}
