"""Copy ORM tables without firing save signals or changing timestamps and primary keys."""
import hashlib
import json
from datetime import datetime, time
from itertools import islice

from django.apps import apps
from django.core.serializers.json import DjangoJSONEncoder
from django.db import connections, transaction

BATCH_SIZE = 500
MASK = (1 << 256) - 1


def model_tables():
    return {
        model._meta.db_table: model
        for model in apps.get_models(include_auto_created=True)
        if model._meta.managed and not model._meta.proxy and not model._meta.swapped
    }


def rows(model, alias, fields):
    return model._base_manager.using(alias).order_by("pk").values_list(
        *(f.attname for f in fields)
    ).iterator(chunk_size=BATCH_SIZE)


class ExactEncoder(DjangoJSONEncoder):
    def default(self, value):
        if isinstance(value, (datetime, time)):
            return value.isoformat()
        return super().default(value)


def fingerprint(iterator):
    """Order-independent digest of typed ORM values, including every column."""
    count = total = xor = 0
    for row in iterator:
        encoded = json.dumps(row, cls=ExactEncoder, sort_keys=True, ensure_ascii=False,
                             separators=(",", ":")).encode()
        number = int.from_bytes(hashlib.sha256(encoded).digest(), "big")
        count += 1
        total = (total + number) & MASK
        xor ^= number
    return count, total, xor


def copy_models(source_alias, target_alias, disposable_tables=(), progress=lambda _: None):
    """Target must be freshly migrated, source must be frozen by the caller."""
    source, target = connections[source_alias], connections[target_alias]
    mapping = model_tables()
    source_tables = set(source.introspection.table_names())
    target_tables = set(target.introspection.table_names())
    expected = set(mapping)
    ignored = {"django_migrations", *disposable_tables}
    for label, actual in (("source", source_tables), ("target", target_tables)):
        missing, unknown = expected - actual, actual - expected - ignored
        if missing or unknown:
            raise RuntimeError(f"{label} schema mismatch: missing={sorted(missing)}, unknown={sorted(unknown)}")
    qn = target.ops.quote_name
    counts = {}
    # Disable SQLite FK enforcement before starting the transaction. Explicitly
    # check all constraints before committing, and re-enable enforcement afterwards.
    with target.constraint_checks_disabled(), transaction.atomic(using=target_alias):
        with target.cursor() as cursor:
            for table in sorted(mapping):
                cursor.execute(f"DELETE FROM {qn(table)}")
            for table, model in sorted(mapping.items()):
                fields = model._meta.local_concrete_fields
                columns = ", ".join(qn(f.column) for f in fields)
                placeholders = ", ".join(["%s"] * len(fields))
                sql = f"INSERT INTO {qn(table)} ({columns}) VALUES ({placeholders})"
                iterator = rows(model, source_alias, fields)
                while batch := list(islice(iterator, BATCH_SIZE)):
                    cursor.executemany(sql, [
                        tuple(f.get_db_prep_save(v, target) for f, v in zip(fields, row))
                        for row in batch
                    ])
                before = fingerprint(rows(model, source_alias, fields))
                after = fingerprint(rows(model, target_alias, fields))
                if before != after:
                    raise RuntimeError(f"Data verification failed for {table}")
                counts[table] = before[0]
                progress(f"{table}: {before[0]} rows verified")
            target.check_constraints()
            cursor.execute("PRAGMA integrity_check")
            if cursor.fetchall() != [("ok",)]:
                raise RuntimeError("SQLite integrity check failed")
    return counts
