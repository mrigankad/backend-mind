# Capacity math

Write every figure with its formula, its input and its assumption. A number without a formula is an opinion.

## Formulas
- Average QPS = requests per day / 86,400.
- Peak QPS = average QPS times peak factor. Use 3 for steady B2B traffic, 5 for consumer traffic with evening peaks, 10 for launches or campaigns.
- Bandwidth (MB/s) = peak QPS times average payload (KB) divided by 1,024.
- Row storage per year = rows per day times average row bytes times 365.
- Total storage = row storage times (1 + index overhead). Use 0.5 as a rough index overhead for OLTP tables, and measure it once the table exists.
- Instances needed = peak QPS divided by measured sustainable QPS per instance, then add one for failover (N+1), then add 30 percent headroom.

## Worked example
Service: order lookup and order creation.
- Requests: 2,000,000 per day, 80 percent reads, 20 percent writes.
- Average QPS: 2,000,000 / 86,400 = about 23.
- Peak factor 5: peak QPS about 116, of which writes about 23.
- Read payload 6 KB, write payload 2 KB.
- Bandwidth at peak: (93 * 6 + 23 * 2) / 1,024 = about 0.6 MB/s.
- Orders stored: 400,000 per day. Average row 1.2 KB. Storage per year: 400,000 * 1.2 KB * 365 = about 175 GB, plus 50 percent index overhead, about 260 GB.
- Measured sustainable QPS on one instance (load test, p95 under 300 ms): 250.
- Instances: 116 / 250 = 0.5, plus one for failover, two instances. Headroom 30 percent is already met.

Decisions the numbers drive:
- Two instances behind a load balancer, not a serverless scale-to-zero design.
- A single database primary is enough for the write rate, with a replica for reads.
- Storage needs a retention policy at 260 GB per year, or an archive job after 13 months.

## How to state assumptions
Write the assumption next to the figure and the owner who can confirm it:
"Peak factor 5 is assumed from the consumer app's usage. Owner: product analytics. Re-check after launch week."

## Common mistakes
- Using the daily total as QPS. Peak is what breaks systems.
- Forgetting fan-out. One user request that calls three services is three calls per request.
- Forgetting the retry multiplier. With 3 attempts, load can triple when every attempt fails, and expected load is 1 + p + p^2 times normal when p is the error rate.
- Averaging latency. Use p95 and p99 and say which.
- Forgetting indexes and replication in storage.
