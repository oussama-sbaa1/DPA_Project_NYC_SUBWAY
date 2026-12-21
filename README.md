# Project title: Critical Stations and Live Disruptions in the New York City Subway

## Domain: public transport, the New York City subway: critical stations and live disruptions

## Main question: Which subway stations are critical for the network, and are live disruptions happening in those stations or not?

## Sub-questions

* Part 1 (Volume): What is the usual ridership in each subway station by hour and day of the week, and by how much does the weather change it?
* Part 2 (Velocity): Right now, which stations have live alerts for disruptions, and how busy are those stations normally at this hour?
* Part 3 (Variety): Which stations are the most central in the New York subway network, and are those central stations also the busiest ones?

## Team: Oussama Sbaa / Mazen Morsy / Abdullah Hameed


## Part 1 (Volume): how to run it

### What you need

- Docker Desktop, with at least 6 GB of memory given to Docker.
- About 15 GB of free disk space: around 5 GB for the raw data, and the rest for the Docker images and the processed data.
- An internet connection to download the data.

### Step 1: Clone the repository

```bash
git clone https://github.com/oussama-sbaa1/DPA_Project_NYC_SUBWAY.git
cd DPA_Project_NYC_SUBWAY
```

### Step 2: Start Docker

```bash
docker compose up -d --build
```

This builds our Jupyter image with Spark and opens Jupyter at http://localhost:8889 (no password).
It also starts Kafka, which is only used in Part 2.

### Step 3: Run the notebooks

Open the `source_code` folder in Jupyter and run the notebooks in this order:

| # | Notebook | What it does | Time | What you should see |
|---|---|---|---|---|
| 1 | `00_download.ipynb` | Downloads the raw MTA and NOAA data into `data/raw` (about 5.1 GB). | 20 to 40 min | 12 ridership CSV files, 12 weather CSV files and 1 stations CSV file |
| 2 | `01_ingest.ipynb` | Reads the CSV files with explicit schemas and writes them as typed Parquet files in `data/bronze`. | 3 to 5 min | 29,375,687 ridership rows, 496 station rows and 11,765 weather rows |
| 3 | `02_clean.ipynb` | Applies our cleaning rules, writes the cleaned tables in `data/silver` and the report `report/Cleaning_Report/cleaning_report.csv`. | about 4 min | 3,620,146 station-hour rows, 445 station complexes and 8,704 weather-hour rows |
| 4 | `03_analyze_stations.ipynb` | Computes the usual ridership by station, day of the week and hour, ranks the busiest stations and draws two figures. | about 2 min | Times Sq-42 St first, with about 129,777 riders per day |
| 5 | `04_analyze_weather.ipynb` | Measures the association between rain, snow and subway ridership, and draws two figures. | about 1 min | light rain -2.0%, heavy rain -1.0%, snow -4.8% |

For each notebook, use **Kernel > Restart Kernel and Run All Cells** and wait until every cell has finished.
Then use **Kernel > Shut Down All Kernels** before you open the next one.
The times above depend on your computer, its memory and your internet connection.

### Step 4: Where the results are

- Cleaning report: `report/Cleaning_Report/cleaning_report.csv`
- Result tables: `results/`
- Figures: `results/figures/` (four figures for Part 1)
- Parquet tables: `data/bronze/`, `data/silver/` and `data/gold/`

### Step 5: Stop Docker

```bash
docker compose down
```


## Part 2 (Velocity, streaming): how to run it

Our producer reads the MTA live subway alerts and sends them to Kafka, in the topic `subway-alerts`.
Spark Structured Streaming cleans them in `06_stream_clean.ipynb`, which writes the topic `subway-alerts-clean`.
Then `07_stream_analysis.ipynb` joins them with our Part 1 table of usual ridership.

| # | Notebook | What it does | Output |
|---|---|---|---|
| 1 | `05_producer_alerts.ipynb` | Producer: replays the recorded sample (or reads the live MTA feed) and sends one JSON message per alert | topic `subway-alerts` (16,078 messages per replay) |
| 2 | `06_stream_clean.ipynb` | Cleans the raw alerts: schema, malformed messages, impossible times, repeats, and stops matched to their station complex | topic `subway-alerts-clean` (18,766 messages), `results/stream_cleaning_report.csv`, `data/stream/set_aside` |
| 3 | `07_stream_analysis.ipynb` | Adds the usual ridership from Part 1, builds 10-minute event-time windows with a 30-minute watermark, ranks the stations with a live alert and runs the watermark experiment | `data/stream/station_alert_windows` (Parquet and checkpoint), `results/live_alert_stations.csv`, `results/figures/live_alert_stations.png`, `results/watermark_experiment.csv` |

You need Docker Desktop for Kafka. Internet is only needed for the first build or the first Spark start
(the Kafka connector is downloaded from Maven) and for the live mode. The replay mode works offline.
Part 1 does not need to be run again: Part 2 uses the small copies of the Part 1 tables in `part1_tables/`.

### Kafka address: it depends on where the notebooks run

`compose.yaml` gives Kafka two addresses:

| Where the notebooks run | Kafka address |
|---|---|
| the Docker Jupyter of `compose.yaml` (http://localhost:8889) | `kafka:9092` |
| WSL, or Python directly on the laptop (outside Docker) | `localhost:9094` |

Where the address is set in each notebook:

| Notebook | Cell | Line to set |
|---|---|---|
| `05_producer_alerts.ipynb` | cell 1 (settings) | `BOOTSTRAP = "kafka:9092"` or `BOOTSTRAP = "localhost:9094"` |
| `06_stream_clean.ipynb` | Setup cell | `KAFKA = "kafka:9092"` or `KAFKA = "localhost:9094"` |
| `07_stream_analysis.ipynb` | Setup cell | nothing to change: it uses `kafka:9092` inside Docker and `localhost:9094` outside. To force an address, run `export KAFKA_BOOTSTRAP=host:port` before starting Jupyter |

If you run the notebooks outside Docker (WSL):
* install Java 17 and the Python libraries once:
  ```
  sudo apt install -y openjdk-17-jdk-headless
  pip install pyspark confluent-kafka==2.6.0 requests pandas pyarrow matplotlib ipykernel
  ```
* the Spark Kafka connector must match your PySpark version. `07` picks the right one by itself.
  In `06` (Setup cell), the line `spark.jars.packages ... spark-sql-kafka-0-10_2.12:3.5.0` only works with PySpark 3.5.0.
  With another version, use `spark-sql-kafka-0-10_2.12:<version>` for Spark 3.x or `spark-sql-kafka-0-10_2.13:<version>` for Spark 4.x.
* open the notebooks from the `source_code` folder, because they use `../` paths, for example
  `/mnt/c/Users/<you>/Desktop/DPA_Project_NYC_SUBWAY/source_code`.

### 1. Start Kafka

Run these commands from the repository folder. If the notebooks run in WSL, Kafka alone is enough:
```
docker compose up -d kafka kafka-init
docker compose ps
```
To use the Docker Jupyter (http://localhost:8889, folder `source_code`), start everything:
```
docker compose up -d --build
docker compose ps
```
`kafka` must be **healthy**. `kafka-init` creates the topics `subway-alerts` and `subway-alerts-clean` and then stops.

### 2. Start from a clean state

Kafka has no volume, so after `docker compose down` the topics are empty again. The Spark checkpoints in `data/stream`
would then point to offsets that no longer exist, so delete this folder every time Kafka is recreated.
On a fresh clone the folder does not exist yet, and you can skip this step.
```
rm -rf data/stream
```
In Windows PowerShell, the same command is:
```
Remove-Item -Recurse -Force data/stream
```

### 3. Main run (in this order)

1. `05_producer_alerts.ipynb`: in cell 1 keep `MODE = "replay"`, `SPEED = 60` and `LATE_PROB = 0.0`, then **Run All**.
   It takes about 2 minutes, and the last replay line is `replay 75/75 ...`.
2. `06_stream_clean.ipynb`: **Run All**. Check that `subway-alerts` has 16,082 messages (16,078 plus our 4 test messages),
   that the cleaning report ends with 18,766 rows, and that the last cell shows 18,766 messages in `subway-alerts-clean`.
   Keep this notebook running.
3. `07_stream_analysis.ipynb`: **Restart**, then **Run All**. Check that the clean topic has 18,766 messages and that
   section 5 prints `latest window starts at (UTC): 2026-11-26 21:40`.

We run the producer first because 06 and 07 check their counts on everything already in the topic.
Both notebooks keep running and process new alerts as they arrive, so in live mode the order does not matter.

In the main run no alert is late, so 07 overwrites `results/watermark_experiment.csv` with a table where nothing is dropped.
The version on GitHub comes from the watermark experiment in step 4. To get it back:
```
git restore results/watermark_experiment.csv
```

The producer has three modes, chosen with `MODE` in cell 1:

| MODE | What it does | Internet |
|---|---|---|
| `"replay"` (default) | sends the recorded sample `stream_sample/alerts_sample.jsonl.gz` again, `SPEED` times faster (60 means one hour of data per minute) | no |
| `"live"` | reads the MTA feed every 60 seconds and sends it, `LIVE_POLLS` times | yes |
| `"record"` | like live, and also saves each raw feed in `stream_sample/alerts_sample_new.jsonl.gz` | yes |

### 4. Watermark experiment (a second, separate run)

Here the producer makes about 10% of the alerts late on purpose: their event time is moved 1 to 30 minutes into the past,
and their field `injected_delay_s` is above 0. Do this on a fresh Kafka, because a second replay into the same topics
would mix the two runs.

1. Stop the kernels of 06 and 07. Then recreate Kafka and delete the checkpoints:
   ```
   docker compose down
   docker compose up -d
   rm -rf data/stream
   ```
   `docker compose up -d` starts Kafka and the Docker Jupyter again (open http://localhost:8889 again).
   If the notebooks run in WSL, `docker compose up -d kafka kafka-init` is enough.
   In Windows PowerShell, delete the checkpoints with `Remove-Item -Recurse -Force data/stream`.
2. `05_producer_alerts.ipynb`: set `LATE_PROB = 0.1` in cell 1, then **Run All**.
3. `06_stream_clean.ipynb`: **Run All**. It gives about 31,600 clean rows, because each late copy has a new event time
   and so counts as a new alert snapshot.
4. `07_stream_analysis.ipynb`: **Restart**, then **Run All**. Section 6 writes `results/watermark_experiment.csv`.
5. This run overwrote the cleaning report of the main run. Restore it, and set `LATE_PROB` back to `0.0` in 05:
   ```
   git restore results/stream_cleaning_report.csv
   ```

### 5. Stop

```
docker compose down
```

### Results

These results come from the recorded sample of Thursday 26 Nov 2026. The latest window is 21:40 to 21:50 UTC,
which is 16:40 in New York.

* 107 station complexes have a live alert, mostly "No Scheduled Service". 21 of them are Staten Island Railway stations,
  which are not in Part 1, so their usual ridership is unknown.
* The 86 others usually have about 125,600 riders entering per hour on that day and at that hour.
* The busiest stations with a live alert are Times Sq-42 St (9,829 riders per hour), 14 St-Union Sq (7,054),
  Fulton St (6,977), 34 St-Herald Sq (6,876) and 59 St-Columbus Circle (5,821).
  The full list is in `results/live_alert_stations.csv` and the figure in `results/figures/live_alert_stations.png`.
* Watermark experiment (`results/watermark_experiment.csv`, 64 micro-batches of 500 alerts in arrival order):

| Watermark | Rows dropped as too late | Late rows kept | Max open windows in memory |
|---|---|---|---|
| 30 minutes (our choice) | 0 | 10,594 | 1,743 |
| 5 minutes | 6,527 | 4,230 | 925 |

With 30 minutes we keep every alert, since the latest one is 30 minutes late. With 5 minutes the job keeps about half
as many windows in memory, but it loses 6,527 rows.

The sample was recorded on US Thanksgiving, so the usual ridership of a normal Thursday is probably higher than the real
ridership on that day.

### The recorded sample

`stream_sample/alerts_sample.jsonl.gz` holds 75 polls of the MTA feed on Thursday 26 Nov 2026, from 20:29 to 21:40 UTC
(15:29 to 16:40 in New York, on US Thanksgiving). That is 71 minutes of event time, 11 different feed snapshots
and 16,078 messages.

### Part 1 tables used by Part 2

`part1_tables/station_profile` gives the usual riders per station complex, day of the week and hour.
`part1_tables/stations` gives the station complex of each GTFS stop ID.
They are small copies of Part 1 results, so Part 2 runs without running Part 1 again.


## Part 3 (Variety, graphs): how to run it

In this part we turn the subway into a graph. Each stop is a vertex, and two stops are linked by an edge when a train goes directly from one to the other.
We already had the stops in Part 1, but not the links between them, so we take the links from the MTA timetable.

Part 1 and Part 2 do not need to be run again, because the results we use here are already in the repository:

| Input | Where it comes from | Used by |
|---|---|---|
| `part1_tables/stations` | Part 1, the 496 stops with their lines and coordinates | 08 |
| `part1_tables/station_profile` | Part 1, the names of the stations and their usual ridership | 08 and 09 |
| `results/station_ranking` | Part 1, the usual riders per day of each station | 10 |
| `results/live_alert_stations.csv` | Part 2, the stations with a live alert | 10 |
| `timetable/gtfs_subway.zip` | the MTA, the timetable of the subway | 08 |

If you ran Part 1 again and want to start from your own tables, copy them into `part1_tables/` first.
Notebook 03 already updates `results/station_ranking`.

```bash
rm -rf part1_tables/stations part1_tables/station_profile
cp -r data/bronze/stations data/gold/station_profile part1_tables/
```
In Windows PowerShell, replace the first line with `Remove-Item -Recurse -Force part1_tables/stations, part1_tables/station_profile`.

### 1. Start Docker

```bash
docker compose up -d --build
```

Our `Dockerfile` installs GraphFrames 0.8.4 for Spark 3.5 in the image, so there is nothing to install by hand.
Outside Docker, you need Java 17 and PySpark 3.5. The notebooks then ask Spark to download the package `graphframes:graphframes:0.8.4-spark3.5-s_2.12`.
Keep `--build` even if you already ran Part 1 or Part 2, because the older image does not contain GraphFrames.
Jupyter opens at http://localhost:8889. Kafka starts too, but it is not used in this part.

### 2. Run the notebooks

Open the `source_code` folder in Jupyter and run the notebooks in this order:

| # | Notebook | What it does | Time | What you should see |
|---|---|---|---|---|
| 1 | `08_build_graph.ipynb` | Builds the graph from our stations table and the MTA timetable, saves it in `part3_tables/` and draws it in `results/figures/subway_graph.png`. | about 1 min | 496 stops, 2,074 train edges and 613 transfer edges, and a figure that looks like the subway map |
| 2 | `09_clean_graph.ipynb` | Cleans the graph, checks our three data quality rules with motif queries and saves the clean graph in `part3_tables/`. | about 1 min 30 | 424 stations and 1,713 edges, all in one connected component |
| 3 | `10_analyze_graph.ipynb` | Finds the most central stations with PageRank and shortest paths, tests how stable the result is, and compares it with the ridership of Part 1 and the live alerts of Part 2. | about 5 min | Times Sq-42 St first, and 9 stations that are in both the 20 most central and the 20 busiest |

For each notebook, use **Kernel > Restart Kernel and Run All Cells** and wait until every cell has finished.
Then use **Kernel > Shut Down All Kernels** before you open the next one, because `10_analyze_graph.ipynb` gives 4 GB of memory to Spark.
As in Part 1, Docker needs at least 6 GB of memory. Once the Docker image is built, the three notebooks run without internet.

### 3. Stop

```bash
docker compose down
```

### The graph before cleaning

`08_build_graph.ipynb` saves two Parquet tables:

| Table | One row is | Columns |
|---|---|---|
| `part3_tables/raw_vertices` | one stop | `id` (GTFS stop ID), `complex_id`, `name`, `borough`, `daytime_routes`, `latitude`, `longitude` |
| `part3_tables/raw_edges` | one link from a stop to another | `src`, `dst`, `relationship`, `route`, `trips` |

The column `relationship` says if the edge is a `train` or a `transfer`, which means that passengers walk from one stop to the other.
For a train edge, `route` is the subway line and `trips` is the number of trains on a weekday. For a transfer, both are empty.

We made three choices when we built the graph:

* We only use the weekday timetable, because it has the most trains and because some lines (B, W and Z) do not run on weekends.
* We keep one edge per line, so that two stops linked by three lines count as better connected than two stops linked by one line.
* The graph is directed, because a few links only exist in one direction.

### The graph after cleaning

`09_clean_graph.ipynb` saves the clean graph in `part3_tables/clean_vertices` and `part3_tables/clean_edges`.
Its vertices are the 424 station complexes that have a ridership in Part 1, so the results can be compared directly.

| Step | What we did | Vertices | Edges |
|---|---|---|---|
| Raw graph | the graph saved by `08_build_graph.ipynb` | 496 | 2,687 |
| S1 | removed the transfers from a stop to itself | 496 | 2,224 |
| S2 | removed the train edges with less than 10 trains a day | 496 | 1,979 |
| DQ1 | merged the stops of the same station complex | 445 | 1,833 |
| DQ2 | gave the lines the same names as in Part 1 (6X becomes 6, for example) | 445 | 1,754 |
| S3 | removed the Staten Island Railway, which is not connected to the subway | 424 | 1,713 |

The two DQ steps repair the violations of our data quality rules, which we find with motif queries:

| Rule | Motif query | Found | Repaired | Left |
|---|---|---|---|---|
| DQ1: two stops with the same `complex_id` are the same station | `(a); (b)` | 73 | 73 | 0 |
| DQ2: a train edge uses a line that stops at both of its stations | `(a)-[e]->(b)` | 440 | 144 | 296 |
| DQ3: a train link exists in both directions | `(a)-[e]->(b); !(b)-[]->(a)` | 18 | 6 | 12 |

We keep the violations that are left because they are real trains. For DQ2 they are mostly night trains, which stop at more stations than during the day.
For DQ3 they are links that the trains only use in one direction, for example at Aqueduct Racetrack.

### Results

* The five most central stations with PageRank are Times Sq-42 St, Broadway Junction, 14 St-Union Sq, Atlantic Av-Barclays Ctr and Lexington Av/59 St.
* Only 9 of the 20 most central stations are also among the 20 busiest. For example, Broadway Junction is 2nd by PageRank but 178th by riders.
* If we remove the 10 most central stations, only 49% of the stations stay connected in one network, against 96% when we remove the 10 busiest ones and 95% with 10 random ones (average of 5 draws).
* The ranking is stable: when we change the settings of PageRank or the edges, 16 to 20 of the 20 stations stay the same.
  With closeness (the average number of stops to the other stations) instead of PageRank, only 8 stay.
* We call a station critical when it is both central and busy. 13 of our 20 critical stations (65%) had a live alert in Part 2, against 20% of all the stations.
  For 12 of them, the alert says that the B, W or Z trains do not run because of Thanksgiving, so it comes from the holiday timetable and not from an accident.

| File | What is in it |
|---|---|
| `results/graph_centrality.csv` | all the stations, with their degree, PageRank, closeness, riders and live alerts |
| `results/critical_stations.csv` | the 20 most critical stations |
| `results/graph_pagerank_sensitivity.csv` | the tests with other settings and other edges |
| `results/graph_robustness.csv` | what is left of the network when we remove stations |
| `results/graph_cleaning_report.csv` | the number of vertices and edges before and after each cleaning step |
| `results/graph_quality_rules.csv` | the violations of our three rules |

The figures are in `results/figures/`: `subway_graph.png`, `pagerank_vs_riders.png`, `graph_robustness.png` and `critical_stations_map.png`.

If you ran Part 2 before on the same computer, `10_analyze_graph.ipynb` finds its windows in `data/stream` and adds one more column,
`windows_with_live_alert`, to the first two files.

### The MTA timetable

`timetable/gtfs_subway.zip` is the MTA version of 28 October 2026, valid from 1 November 2026 to 15 May 2027.
The MTA updates this file from time to time, which would change our counts, so we keep the version we used in the repository.
If you want to try the newest version, delete the file and run `08_build_graph.ipynb` again, and the notebook will download it.

This timetable is more recent than our ridership data (July 2024 to June 2025), so some routes may have changed in between.


## What is in the repository

- `source_code/`: the notebooks.
  - `explore_one_month.ipynb`: our first look at the July 2024 ridership data.
  - `00_download.ipynb`: downloads the raw data.
  - `01_ingest.ipynb`: reads the CSV files and writes the bronze Parquet tables.
  - `02_clean.ipynb`: cleans the data and writes the silver tables.
  - `03_analyze_stations.ipynb`: usual ridership per station, day and hour.
  - `04_analyze_weather.ipynb`: how ridership changes with the weather.
  - `05_producer_alerts.ipynb`: Part 2, Kafka producer of the MTA subway alerts (replay, live or record).
  - `06_stream_clean.ipynb`: Part 2, cleaning of the alerts with Structured Streaming.
  - `07_stream_analysis.ipynb`: Part 2, live alerts joined with the usual ridership, windows and watermark experiment.
  - `08_build_graph.ipynb`: Part 3, builds the graph of the subway from the stations and the MTA timetable.
  - `09_clean_graph.ipynb`: Part 3, cleans the graph and checks our data quality rules with motif queries.
  - `10_analyze_graph.ipynb`: Part 3, most central stations, sensitivity tests, and link with Part 1 and Part 2.
- `Dockerfile` and `compose.yaml`: our Jupyter image with Spark, the Kafka connector and GraphFrames, and the Kafka services for Part 2.
- `stream_sample/`: Part 2, the recorded sample of the MTA alerts feed (75 polls), used by the replay mode.
- `part1_tables/`: small copies of the Part 1 tables `station_profile` and `stations`, used by Part 2 and Part 3.
- `timetable/`: Part 3, the MTA subway timetable that gives the edges of the graph.
- `part3_tables/`: Part 3, the vertices and the edges of the graph, before and after cleaning.
- `documentation/`: our one-page project proposal (`NYC_Subway_Proposal_OnePage.pdf`) and `problems_log.md`,
  the data problems we found while exploring the data, with our idea for each fix.
- `results/`: the result tables, and `figures/` with nine figures (four from Part 1, one from Part 2 and four from Part 3).
- `report/`: the report of each part, and `weather_analysis/` with our notes on the weather results.
  `02_clean.ipynb` also writes the folder `Cleaning_Report/` here.
- `TP's References/`: the course lab notebooks on Kafka and Spark Structured Streaming that we used as a reference for Part 2.
- `data/`: created when the notebooks run (`raw`, `bronze`, `silver`, `gold`, and `stream` for Part 2).
  It is not on GitHub because of its size.


## Data sources and licences

| Dataset | Source | Licence |
|---|---|---|
| MTA Subway Hourly Ridership 2020 to 2024, and Beginning 2025 | data.ny.gov/d/wujg-7c2s and data.ny.gov/d/5wq4-mkjj | OPEN-NY Terms of Use |
| MTA Subway Stations | data.ny.gov/d/39hk-dx4f | OPEN-NY Terms of Use |
| NOAA Local Climatological Data v2, Central Park (USW00094728) | ncei.noaa.gov | U.S. public domain, cite NOAA |
| MTA subway alerts feed (GTFS-realtime as JSON, free, no API key) | api-endpoint.mta.info | MTA developer terms of use |
| MTA subway timetable (GTFS, free, no API key) | rrgtfsfeeds.s3.amazonaws.com/gtfs_subway.zip | MTA developer terms of use |
