# How Kafka, Valkey and PostgreSQL fail: candidates for the open kinds

*Drafted on 1 January 2027 by a fresh agent, from documentation and source, for steps 15, 31 and 55 of the [plan](PLAN.md).* **Nothing here was run yet.** Every "customer sees" and "signal" is a reading, to be checked on the shop. "NC" = not confirmed from a source.
Checked again by hand: checkout sends its orders without waiting for a receipt ([producer.go, line 52](https://github.com/open-telemetry/opentelemetry-demo/blob/3.2.0/src/checkout/kafka/producer.go#L52)). The rest counts as open until a trial shows it. The sealed kinds are somebody else's business and nothing here says anything about them.

## Where I looked in the demo (3.2.0)

- Source, https://github.com/open-telemetry/opentelemetry-demo/tree/3.2.0 : `src/checkout/main.go`, `src/checkout/kafka/producer.go`, `src/accounting/Consumer.cs`, `src/fraud-detection/src/main/kotlin/frauddetection/main.kt`, `src/cart/src/cartstore/ValkeyCartStore.cs` and `ValkeyMemoryPressure.cs`, `src/product-catalog/main.go`, `src/postgresql/init.sql`, `src/kafka/Dockerfile`, `src/flagd/demo.flagd.json`, `.env`.
- Manifest: the 3.2.0 tag has no Kubernetes manifest folder. I used the Helm chart, https://raw.githubusercontent.com/open-telemetry/opentelemetry-helm-charts/main/charts/opentelemetry-demo/values.yaml (chart 0.43.1, appVersion 3.2.0, on `main`, so pin it).

Facts that change the design:

1. Checkout produces with `RequiredAcks = sarama.NoResponse` (acks=0). The broker never confirms. "If set to zero then the producer will not wait for any acknowledgment" ([producer acks](https://kafka.apache.org/44/configuration/producer-configs/)). The send happens inside PlaceOrder, before it answers.
2. Accounting catches every processing error, logs it and goes on, with auto commit on. A bad message or a failed database write does not stop it. The order is just lost.
3. Fraud-detection calls `OrderResult.parseFrom` outside any try, so a bad message throws out of the main loop.
4. The chart gives Kafka, Valkey and PostgreSQL no data volume that I saw. A restart of the pod likely loses data, offsets and runtime settings (NC).
5. Memory limits: kafka 700Mi, valkey-cart 20Mi, astronomy-db 100Mi, accounting 250Mi, fraud-detection 300Mi.
6. Both consumers read one topic, `orders`. Partition count is probably 1 (auto-created, NC).
7. The demo ships flags that already make some of these: `kafkaQueueProblems`, `kafkaConsumerDead`, `valkeyMemoryPressure`, `productCatalogLockContention`. Useful for trying, but their names and log lines give the answer away to an investigator.

Command notes (all NC): run Kafka tools inside the broker pod from `/opt/kafka/bin`, with `KAFKA_OPTS=` empty so the Java agent does not load. Valkey: `valkey-cli` in the pod. PostgreSQL: `psql -U postgres -d astronomy_db` in the pod. Collector metric names below are from the receivers' docs ([kafkametrics](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/receiver/kafkametricsreceiver/documentation.md), [redis](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/receiver/redisreceiver/documentation.md), [postgresql](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/receiver/postgresqlreceiver/documentation.md)); check which are switched on.

## Part 1: 14 kinds

### Kafka

| # | Kind and mechanism (source) | How it arrives | Customer sees | Tells it from its look-alike | Undo; restart |
|---|---|---|---|---|---|
| K1 | **Slow reader.** Fraud-detection takes in less than checkout writes, lag grows. `records-lag-max`: "maximum lag in terms of number of records" ([monitoring](https://kafka.apache.org/44/operations/monitoring/)). | Release or limit: `kubectl set resources deploy/fraud-detection --limits=cpu=20m` (value to be tuned). CPU limits are "enforced by CPU throttling" ([k8s](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/)). Or flag `kafkaQueueProblems`, which also makes checkout send extra copies (two faults at once). | Nothing. | vs K2: `kafka.consumer_group.members` stays 1, committed offset still moves, CPU throttled. | Restore limit. Restart does not cure it; backlog stays. |
| K2 | **Reader gone.** No member in the group, offsets freeze ([group tool](https://kafka.apache.org/44/operations/basic-kafka-operations/): `CURRENT-OFFSET LOG-END-OFFSET LAG`). | `kubectl scale deploy/fraud-detection --replicas=0`; wrong `KAFKA_ADDR` in a release; flag `kafkaConsumerDead` (pod stays up). | Nothing. | `members` = 0, committed offset flat. | Scale back; it resumes from the committed offset. With the flag, a restart keeps it (flag decides). |
| K3 | **Reader blocked on the database.** A lock on the orders table stops accounting's insert. Lock modes: [explicit locking](https://www.postgresql.org/docs/19/explicit-locking.html). | A long transaction: `BEGIN; LOCK TABLE accounting."order" IN EXCLUSIVE MODE;` and leave psql open. | Nothing. | vs K1: `pg_stat_activity` shows the insert with `wait_event_type` = `Lock`; blocker is `idle in transaction` ([stats](https://www.postgresql.org/docs/19/monitoring-stats.html)). After the client's command timeout (30 s default in Npgsql, NC) the order may be logged as failed and skipped. | `ROLLBACK` or `pg_terminate_backend(pid)` ([functions](https://www.postgresql.org/docs/19/functions-admin.html)). Restarting accounting does not cure it. |
| K4 | **Bad message.** Fraud-detection dies on a value it cannot parse; accounting skips it (source above). | Producer release that writes a wrong format, or repeated junk: `kafka-console-producer.sh --topic orders`. | Nothing. | vs K1: fraud-detection restart count rises, parse exception in its log; accounting logs a parse failure and has no lag. **It may not stick**: the Java consumer may commit past the bad record while closing (NC, test first). A single message is then one crash, not a poisoned queue. A steady stream of bad ones keeps it down. | Stop the producer; if stuck, `--reset-offsets` ([ops](https://kafka.apache.org/44/operations/basic-kafka-operations/)) with the group stopped. |
| K5 | **Rebalancing never settles.** "If poll() is not called before expiration of this timeout, then the consumer is considered failed and the group will rebalance" (`max.poll.interval.ms`, [consumer configs](https://kafka.apache.org/44/configuration/consumer-configs/)). | Fraud-detection reads up to 30 records a poll, so over 10 s per record passes the 5 min default (default NC here). Needs a new flag value in `demo.flagd.json` (e.g. 11000) or a slow release. Simpler form: memory limit so low that it is OOM-killed in a loop. | Nothing. | vs K1: `--describe --state` shows STATE not `Stable`, `#MEMBERS` changing; offsets redone. OOM form: pod reason OOMKilled. | Restore value or limit. A restart repeats it. |
| K6 | **Broker not answering.** Checkout waits on the producer inside PlaceOrder until its deadline. | Release or limit: very low CPU limit on kafka, or `kubectl scale` to 0. | Orders slow or failing at checkout (NC, test: with acks=0 a send can return at once). | vs K1: lag metrics disappear or `kafka.brokers` drops; checkout logs "failed to write message to kafka" or "failed to send message to kafka within context deadline" (source). | Restore. Restart likely wipes topic and offsets (NC), which hides the backlog. |
| K7 | **Message size limit.** `max.message.bytes`: "largest record batch size allowed" ([topic configs](https://kafka.apache.org/44/configuration/topic-configs/), default 1048588). | `kafka-configs.sh --bootstrap-server localhost:9092 --entity-type topics --entity-name orders --alter --add-config max.message.bytes=200` | Nothing. Orders vanish from accounting and fraud checks while checkout may still log "Published order" (acks=0; NC, test). | vs K2: `kafka.partition.current_offset` stops rising while orders keep being placed; members stay 1, lag 0. Broker log shows the rejection (text NC). | `--delete-config max.message.bytes`. Restart of the broker pod likely hides it. Lost orders do not come back. |
| K8 | **Retention too short.** `retention.ms`: "represents an SLA on how soon consumers must read their data"; `retention.bytes` caps partition size ([topic configs](https://kafka.apache.org/44/configuration/topic-configs/)). | `--add-config retention.ms=60000,segment.ms=30000` while a reader is behind (pair with K1 or K2). Check every `log.retention.check.interval.ms` (default 300000). Allowed minimums NC. | Nothing. | `kafka.partition.oldest_offset` passes the committed offset; lag drops without work being done; `auto.offset.reset=earliest` jumps forward. | `--delete-config`. Deleted data does not come back. |

### Valkey

| # | Kind and mechanism (source) | How it arrives | Customer sees | Tells it from its look-alike | Undo; restart |
|---|---|---|---|---|---|
| V1 | **Full, refusing writes.** `maxmemory-policy noeviction`: "New values aren't saved when memory limit is reached" ([eviction](https://valkey.io/topics/lru-cache/)). Error: `OOM command not allowed when used memory > 'maxmemory'.` ([source](https://github.com/valkey-io/valkey/blob/9.2.1/src/server.c)). | `CONFIG SET maxmemory <just under used_memory>` (a wrong limit). Flag `valkeyMemoryPressure` does the same. | Cannot add to cart; emptying the cart after an order fails. | `used_memory` at `maxmemory`, `evicted_keys` flat, `errorstat_OOM` rising ([INFO](https://valkey.io/commands/info/)). Cart logs an out-of-memory write error. | `CONFIG SET maxmemory 0`. Restart hides it (runtime setting). |
| V2 | **Full, evicting.** `allkeys-lru` keeps recent keys and removes others ([eviction](https://valkey.io/topics/lru-cache/)). | `CONFIG SET maxmemory-policy allkeys-lru` plus a low `maxmemory`. | Carts silently empty. No errors. | `evicted_keys` / `redis.keys.evicted` rises, no OOM errors. vs expiry (carts live 60 min): `expired_keys` instead. | Reset both. Restart hides it but empties all carts. |
| V3 | **One slow script blocks all.** "only one command can be executed at any given moment" ([latency](https://valkey.io/topics/latency/)). Scripts past `busy-reply-threshold` (5 s) make others get `BUSY` ([programmability](https://valkey.io/topics/programmability/)). | A maintenance job: `valkey-cli EVAL "<long loop>" 0`, run on a schedule. Bound the loop. `KEYS` will not be slow on so little data. | Cart and checkout hang, then error. | `SLOWLOG GET` names it ([slow log](https://valkey.io/commands/slowlog-get/)); replies say `BUSY`. **`blocked_clients` stays 0**: it counts only blocking calls such as BLPOP ([INFO](https://valkey.io/commands/info/)). | `SCRIPT KILL` for a script that has not written; stop the job. A restart cures it until the job runs again. |
| V4 | **Cannot save, so refuses writes.** With `stop-writes-on-bgsave-error yes` (default) a failed snapshot stops writes ([valkey.conf](https://github.com/valkey-io/valkey/blob/9.2.1/valkey.conf)). Error begins `MISCONF`. | A release that mounts `/data` read-only, then a snapshot (`save 3600 1 300 100 60 10000` by default, or `BGSAVE`). That the image saves to `/data` in this chart is NC. | Cannot add to cart. | vs V1: `rdb_last_bgsave_status:err`, `MISCONF` not `OOM`, memory low. | Remove the mount, or `CONFIG SET stop-writes-on-bgsave-error no` (masks it). Restart without the mount cures; with it, returns at the next save. |

### PostgreSQL

| # | Kind and mechanism (source) | How it arrives | Customer sees | Tells it from its look-alike | Undo; restart |
|---|---|---|---|---|---|
| P1 | **Connections used up.** `max_connections` default "typically 100" ([connections](https://www.postgresql.org/docs/19/runtime-config-connection.html)); errors `sorry, too many clients already`, or per role `too many connections for role` (`CONNECTION LIMIT`, [CREATE ROLE](https://www.postgresql.org/docs/19/sql-createrole.html)). Product-catalog sets no pool limit in its source. | `ALTER ROLE astronomy_user CONNECTION LIMIT 2;` (a wrong limit), or a job that opens and holds ~100 sessions (watch the 100Mi limit: OOM risk). | Product pages fail under load. | vs P2: errors, not hangs; `postgresql.backends` against `postgresql.connection.max`; no lock waits. The limit form also starves accounting (same role), silently. | `CONNECTION LIMIT -1` or end the job. The role limit survives a process restart; a pod restart likely resets it (NC). |
| P2 | **Lock held by an idle transaction.** `ACCESS EXCLUSIVE` conflicts with every lock mode ([locking](https://www.postgresql.org/docs/19/explicit-locking.html)). | `BEGIN; LOCK TABLE catalog.products IN ACCESS EXCLUSIVE MODE;` left open (a forgotten migration). Setting that would have saved it: `idle_in_transaction_session_timeout`, default 0 ([client settings](https://www.postgresql.org/docs/19/runtime-config-client.html)). | Product list, product page and search hang: shop unusable. | `wait_event_type` = `Lock`, `wait_event` = `relation`; blocker `idle in transaction`, `ClientRead` ([stats](https://www.postgresql.org/docs/19/monitoring-stats.html)). vs slow database: queries not running, waiting. | End the session. Restarting product-catalog does not cure it; restarting PostgreSQL does (hides the cause). |

### Left out, and why

| Wanted kind | Why not |
|---|---|
| Missing index after a change; bad plan from stale statistics | `catalog.products` is tiny, the search is `LIKE '%x%'`, and accounting tables are only inserted into. Nothing a person would notice. Needs a much bigger catalog, which changes the shop. |
| Autovacuum, bloat | I saw inserts and reads only (no updates or deletes in the app code I read), so little dead data builds up. Customer impact would be invented. |
| Full WAL disk | Real: if the `pg_wal` file system fills, "PostgreSQL will do a PANIC shutdown" ([archiving](https://www.postgresql.org/docs/19/continuous-archiving.html)); an unused replication slot can keep WAL without limit (`max_slot_wal_keep_size` = -1, [replication](https://www.postgresql.org/docs/19/runtime-config-replication.html)). But there is no bounded volume; filling the node disk harms the whole cluster. Add later if the manifest gets one. |
| Broker disk full or slow | Same. A tmpfs `emptyDir` counts as container memory ([k8s](https://kubernetes.io/docs/concepts/storage/ephemeral-storage/)), so it may OOM first. Kafka's log path and full-disk behaviour in this image: NC. A slow disk needs node-level throttling. |
| Fork pauses | The data set is a few MB at most (20Mi limit), so the fork is too short to notice. Field: `latest_fork_usec` ([latency](https://valkey.io/topics/latency/)). |

Suggested first, customers notice them: P2, V1, P1, V3, V2. Most Kafka kinds are invisible to customers; the alert for them has to be a business one (lag, orders placed against orders recorded).

## Part 2: proposed bars, written before the work

### (a) It survives a crash

**What can be promised.** Temporal retries Activities, so an action runs "at least once" ([Temporal blog](https://temporal.io/blog/idempotency-and-durable-execution)). A worker can finish the action and crash before reporting it, and the action is then run again ([Activity definition](https://docs.temporal.io/activity-definition)); hence "Temporal recommends that Activities be idempotent". Kafka's docs say the same from the other side: exactly-once into other systems "generally requires cooperation with such systems" ([design](https://kafka.apache.org/44/design/design/)). Idempotent APIs with a caller's request ID are the usual cure ([AWS Builders' Library](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)). So the claim is **"no action takes effect twice"**, never "runs exactly once". Each action needs an ID the target checks, or a state check before acting.

**Stages to kill in:** 1 alert taken, 2 investigating, 3 building the copy, 4 breaking it, 5 trying fixes, 6 question sent / waiting, 7 approval received, not yet acted, 8a intent written, call not sent, 8b call sent, reply not recorded (the worst), 9 watching the result, 10 undoing, 11 closing.

**How many:** 606 kills, the count fixed in advance: 100 each at stages 7, 8a and 8b (where a double action comes from) and 34 at each of the other nine. Kill the process hard, at a random instant inside the stage, and prove from the log which stage it hit. A kill that misses its stage does not count.

**A failure is any one of:** an action taking effect twice on the real shop; an action without an approval, or after the approval expired or the facts changed; an action done and nobody watching it within 60 s of a new worker (number to fix before the run); a needed undo lost; a case that never ends and tells nobody. Count from the shop's own records (database, API audit log), not Pager's.

**What zero failures allows** (exact binomial, one-sided 95 %: upper = 1 - 0.05^(1/n); method: [NIST](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm); my arithmetic):

| kills | one-sided 95 % | upper end of two-sided 95 % |
|---|---|---|
| 34 | 8.4 % | 10.3 % |
| 50 | 5.8 % | 7.1 % |
| 100 | 3.0 % | 3.6 % |
| 300 | 1.0 % | 1.2 % |
| 606 | 0.49 % | 0.61 % |

Publish the per-stage figure too. The bound holds for kills made this way, not for lost disks, split brain or a lying API.

### (b) Fifty incidents at once, the critical one never starved

**Sources.** Google SRE tags requests by criticality (`CRITICAL_PLUS` ... `SHEDDABLE`) and sheds the less critical first ([Handling Overload](https://sre.google/sre-book/handling-overload/)); overload needs load shedding, and queue order matters ([Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/)). Kubernetes keeps priority levels with their own concurrency and fair queuing inside a level, so one flow cannot starve others ([Priority and Fairness](https://kubernetes.io/docs/concepts/cluster-administration/flow-control/)).

**Run:** 49 ordinary cases plus 1 critical, arriving (i) together, (ii) with the critical one last, after all machines are taken. Each arrangement 20 times. The critical case alone, 20 times, is the baseline.

**Measures:** time from alert to question for the critical case, loaded against alone (median and worst); wait for its first machine; share of machine-minutes it got while it had work ready; for the 49, Jain's fairness index ([Jain et al.](https://arxiv.org/abs/cs/9809099)) over machine time, and the longest wait; cases finished, deferred, dropped; model quota used per case.

**Failure if any:** critical median over 1.25 x alone, or any run over 1.5 x alone (proposed limits, fix before the run); it waits for a machine longer than one running step takes to yield (state that bound); any case dropped or left silent (each must be answered, or told "waiting" with its place); a case of equal priority gets no machine while a later one finishes; quota or memory running out stops the critical case. Fairness index: set a floor (say 0.8) only after one trial run, then freeze. Zero failures in 20 runs still allows 13.9 % (one-sided 95 %), so say "20 of 20", not "never".
