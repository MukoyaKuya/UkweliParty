#!/bin/sh
# Run in a disposable PostgreSQL client with a read-only docs14 mount.
set -eu
test "$PGHOST" = db14
test "$POSTGRES_DB" = trial14
test -d /docs/member_cards
work=$(mktemp -d)
target="restore14_$$"
pg_dump -U postgres -Fc -f "$work/data.dump" trial14
cp -a /docs "$work/files"
createdb -U postgres "$target"
pg_restore -U postgres --exit-on-error -d "$target" "$work/data.dump"
query="SELECT uuid, membership_card FROM users_member ORDER BY uuid"
psql -U postgres -XAt -v ON_ERROR_STOP=1 -d trial14 -c "$query" > "$work/source"
psql -U postgres -XAt -v ON_ERROR_STOP=1 -d "$target" -c "$query" > "$work/restored"
diff "$work/source" "$work/restored"
diff -r /docs "$work/files"
cards=0
while IFS='|' read -r uuid file; do
    test -n "$file" || continue
    case "$file" in
        member_cards/ukweli_party_card_"$uuid".pdf) ;;
        *) exit 1 ;;
    esac
    test "$(head -c 4 "$work/files/$file")" = '%PDF'
    cards=$((cards+1))
done < "$work/restored"
test "$cards" -gt 0
echo "Verified $cards restored cards"
