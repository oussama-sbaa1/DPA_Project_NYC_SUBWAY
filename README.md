# Project title : Critical Stations and Live Disruptions in the New York City Subway



## Domain : public transport, the New York City subway: critical stations and live disruptions



## Main question : Which subway stations are critical for the network, and are live disruptions happening in those stations or not?



## Sub-questions

* Part 1 (Volume): What is the usual ridership in each subway station by hour and day of the week, and

by how much does the weather change it?

* Part 2 (Velocity): Right now, which stations have live alerts for disruptions, and how busy

are those stations normally at this hour?

* Part 3 (Variety): Which stations are the most central in the New York subway network, and are

those central stations also the busiest ones?



## Team : Oussama Sbaa / Mazen Morsy / Abdullah Hameed


## Part 1: How to Reproduce the Entire Pipeline

### Prerequisites

Before running the project, ensure you have:

- **Docker Desktop** installed, with at least **6 GB of memory** allocated.
- **15 GB of free disk space** (approximately 5 GB for the raw datasets and additional space for Docker images and processed data).
- A stable **internet connection** to download the datasets.

### Step 1: Clone the GitHub Repository

Open a terminal and execute:

```bash
git clone https://github.com/oussama-sbaa1/DPA_Project_NYC_SUBWAY.git
cd DPA_Project_NYC_SUBWAY
```

### Step 2: Start the Docker Environment

Build and start the Docker containers:

```bash
docker compose up -d --build
```

### Step 3: Execute the Notebooks

Run the following notebooks **in the specified order**:

| # | Notebook | Description | Estimated Time | Expected Output / Verification |
|---|---|---|---|---|
| 1 | `00_download.ipynb` | Downloads the raw MTA and NOAA datasets into `data/raw` (approximately 5.1 GB). | 20–40 min | 12 ridership CSV files, 12 weather CSV files, and 1 stations CSV file |
| 2 | `01_ingest.ipynb` | Reads CSV files using explicit schemas and converts them into typed Parquet files (`data/bronze`). | 3–5 min | 29,375,687 ridership rows, 496 station rows, and 11,765 weather rows |
| 3 | `02_clean.ipynb` | Applies cleaning rules and generates cleaned datasets (`data/silver`) and `results/cleaning_report.csv`. | ~4 min | 3,620,146 station-hour rows, 445 station complexes, and 8,704 weather-hour rows |
| 4 | `03_analyze_stations.ipynb` | Calculates usual ridership by station, weekday, and hour; identifies the busiest stations; and generates two figures. | ~2 min | Times Sq–42 St ranked first, with approximately 129,777 riders per day |
| 5 | `04_analyze_weather.ipynb` | Analyzes the association between rain, snow, and subway ridership; generates two figures. | ~1 min | Light rain: −2.0%, heavy rain: −1.0%, snow: −4.8% |

**Notebook execution instructions:**

1. Open the notebook in Jupyter.
2. Select **Kernel → Restart Kernel and Run All Cells**.
3. Wait until all cells finish executing.
4. Select **Kernel → Shut Down All Kernels** before opening the next notebook.
5. Repeat until all five notebooks have been executed.

> **Note:** Execution times are approximate and depend on your computer's hardware, available memory, and internet connection.

### Step 4: View the Results

After the pipeline completes, the following outputs are available:

- **Cleaning report:** `report/Cleaning_Report`
- **Result tables (CSV):** `results/`
- **Generated figures:** `results/figures/`
- **Processed Parquet datasets:** `data/bronze/`, `data/silver/`, and `data/gold/`

The analysis generates four figures illustrating subway ridership patterns and weather-associated changes.

### Step 5: Stop the Docker Environment

When finished, stop and remove the running containers:

```bash
docker compose down
```

---

## Repository Structure

The repository is organized into the following directories:

- **`source_code/`** — Jupyter notebooks containing the implementation:
  - `explore_one_month.ipynb` — Initial exploration of July 2024 ridership data.
  - `00_download.ipynb` — Downloads the raw datasets.
  - `01_ingest.ipynb` — Ingests CSV files and creates Bronze-layer Parquet tables.
  - `02_clean.ipynb` — Cleans and transforms the datasets into Silver-layer tables.
  - `03_analyze_stations.ipynb` — Analyzes station ridership patterns.
  - `04_analyze_weather.ipynb` — Analyzes weather-associated ridership changes.
  - `05_producer_alerts.ipynb` — Part 2: Kafka producer of the MTA subway alerts (replay, live or record).
  - `06_stream_clean.ipynb` — Part 2: Structured Streaming cleaning of the alerts.
  - `07_stream_analysis.ipynb` — Part 2: live alerts joined with the usual ridership, windows, watermark experiment.

- **`stream_sample/`** — Part 2: recorded sample of the MTA alerts feed (75 polls), used by the replay mode.

- **`part1_tables/`** — Part 2: small copies of the Part 1 tables `station_profile` and `stations`.

- **`documentation/`** — Project documentation:
  - `NYC_Subway_Proposal_OnePage` — Initial project proposal.
  - `problems_log.md` — Documented data-quality issues and observations.

- **`results/`** — Generated analysis tables and visualizations.
  - `figures/` — Four generated figures.

- **`report/`** — Project deliverables:
  - `Cleaning_Report` — Cleaning report.
  - `NYC_Subway_Part1_Delivrable_Report` — Final Part 1 report.

- **`data/`** — Generated locally during pipeline execution (not stored on GitHub because of its size):
  - `raw/` — Original downloaded CSV files.
  - `bronze/` — Ingested datasets stored as typed Parquet.
  - `silver/` — Cleaned datasets ready for analysis.
  - `gold/` — Processed analytical datasets.

> **Important:** The `data/` directory is generated during execution and is not included in the GitHub repository.









Data sources and licences

| Dataset | Source | Licence |
|---|---|---|
| MTA Subway Hourly Ridership 2020–2024 and Beginning 2025 | data.ny.gov/d/wujg-7c2s · data.ny.gov/d/5wq4-mkjj | OPEN-NY Terms of Use |
| MTA Subway Stations | data.ny.gov/d/39hk-dx4f | OPEN-NY Terms of Use |
| NOAA Local Climatological Data v2, Central Park (USW00094728) | ncei.noaa.gov | U.S. public domain, cite NOAA |









## Part 2 (Velocity, streaming): how to run it

The MTA live subway alerts are read by our producer and sent to Kafka (topic `subway-alerts`).
Spark Structured Streaming cleans them (`06_stream_clean.ipynb`, writes topic `subway-alerts-clean`)
and joins them with our Part 1 table of usual ridership (`07_stream_analysis.ipynb`).

| # | Notebook | What it does | Output |
|---|---|---|---|
| 1 | `05_producer_alerts.ipynb` | Producer: replays the recorded sample (or reads the live MTA feed) and sends one JSON message per alert | topic `subway-alerts` (16,078 messages per replay) |
| 2 | `06_stream_clean.ipynb` | Cleans the raw alerts (schema, malformed, anomalies, repeats, stop → station complex) | topic `subway-alerts-clean` (18,766 messages), `results/stream_cleaning_report.csv`, `data/stream/set_aside` |
| 3 | `07_stream_analysis.ipynb` | Adds the usual ridership (Part 1), 10-minute event-time windows with a 30-minute watermark, ranking of the stations with a live alert, watermark experiment | `data/stream/station_alert_windows` (Parquet + checkpoint), `results/live_alert_stations.csv`, `results/figures/live_alert_stations.png`, `results/watermark_experiment.csv` |

**Requirements:** Docker Desktop (for Kafka). Internet is only needed for the first build / first Spark start
(the Kafka connector is downloaded from Maven) and for the live mode; the replay mode works offline.
Part 1 does **not** need to be re-run: Part 2 uses the small copies of the Part 1 tables in `part1_tables/`.

### Kafka address: where you run the notebooks matters

`compose.yaml` gives Kafka two addresses:

| Notebooks run in... | Kafka address |
|---|---|
| the Docker Jupyter of `compose.yaml` (http://localhost:8889) | `kafka:9092` |
| WSL, or Python directly on the laptop (outside Docker) | `localhost:9094` |

Where it is set in each notebook:

| Notebook | Cell | Line to set |
|---|---|---|
| `05_producer_alerts.ipynb` | cell 1 (settings) | `BOOTSTRAP = "kafka:9092"` or `BOOTSTRAP = "localhost:9094"` |
| `06_stream_clean.ipynb` | Setup cell | `KAFKA = "kafka:9092"` or `KAFKA = "localhost:9094"` |
| `07_stream_analysis.ipynb` | Setup cell | nothing to edit: it uses `kafka:9092` inside Docker and `localhost:9094` otherwise. To force an address: `export KAFKA_BOOTSTRAP=host:port` before starting Jupyter |

**Outside Docker (WSL) only:**
* install Java 17 and the Python libraries once:
  ```
  sudo apt install -y openjdk-17-jdk-headless
  pip install pyspark confluent-kafka==2.6.0 requests pandas pyarrow matplotlib ipykernel
  ```
* the Spark-Kafka connector must match your PySpark version. `07` picks it automatically.
  In `06` (Setup cell) the line `spark.jars.packages ... spark-sql-kafka-0-10_2.12:3.5.0` only works with PySpark 3.5.0:
  with another version use `spark-sql-kafka-0-10_2.12:<version>` (Spark 3.x) or `spark-sql-kafka-0-10_2.13:<version>` (Spark 4.x).
* open the notebooks from the `source_code` folder (they use `../` paths), e.g.
  `/mnt/c/Users/<you>/Desktop/DPA_Project_NYC_SUBWAY/source_code`.

### 1. Start Kafka
Run these from the repository folder. Kafka only (enough when the notebooks run in WSL):
```
docker compose up -d kafka kafka-init
docker compose ps
```
Or Kafka **and** the Docker Jupyter (http://localhost:8889, folder `source_code`):
```
docker compose up -d --build
docker compose ps
```
`kafka` must be **healthy**. `kafka-init` creates the topics `subway-alerts` and `subway-alerts-clean`, then stops.

### 2. Start from a clean state
Kafka has no volume: after `docker compose down` the topics are empty again. The Spark checkpoints in `data/stream`
would then point to offsets that do not exist any more, so delete them **every time Kafka was recreated**:
```
rm -rf data/stream
```

### 3. Main run (in this order)
1. **`05_producer_alerts.ipynb`**: in cell 1 keep `MODE = "replay"`, `SPEED = 60`, `LATE_PROB = 0.0`, then **Run All**
   (about 2 minutes). The last replay line is `replay 75/75 ...`.
2. **`06_stream_clean.ipynb`**: **Run All**. Check: `subway-alerts` has 16,082 messages (16,078 + our 4 test messages),
   the cleaning report ends with 18,766 rows, and the last cell shows 18,766 messages in `subway-alerts-clean`.
   Keep this notebook running.
3. **`07_stream_analysis.ipynb`**: **Restart**, then **Run All**. Check: the clean topic has 18,766 messages and
   section 5 prints `latest window starts at (UTC): 2026-11-26 21:40`.

We run the producer first because 06 and 07 check their counts on everything already in the topic.
(06 and 07 also keep running and process new alerts, so the live mode works with any order.)

`MODE` options of the producer (cell 1):

| MODE | What it does | Internet |
|---|---|---|
| `"replay"` (default) | sends the recorded sample `stream_sample/alerts_sample.jsonl.gz` again, `SPEED` times faster (60 = one hour of data per minute) | no |
| `"live"` | reads the MTA feed every 60 seconds and sends it, `LIVE_POLLS` times | yes |
| `"record"` | like live, and saves each raw feed in `stream_sample/alerts_sample_new.jsonl.gz` | yes |

### 4. Watermark experiment (a second, separate run)
The producer makes about 10% of the alerts late on purpose (event time 1 to 30 minutes in the past, `injected_delay_s > 0`).
Do it on a **fresh** Kafka: replaying a second time into the same topics would mix the two runs.
1. Restart the kernels of 06 and 07, then:
   ```
   docker compose down
   docker compose up -d kafka kafka-init
   rm -rf data/stream
   ```
2. `05_producer_alerts.ipynb`: set `LATE_PROB = 0.1` in cell 1, **Run All**.
3. `06_stream_clean.ipynb`: **Run All** (about 31,600 clean rows: each late copy has a new event time, so it is a new alert snapshot).
4. `07_stream_analysis.ipynb`: **Restart**, **Run All**. Section 6 writes `results/watermark_experiment.csv`.
5. This run overwrote the cleaning report of the main run: restore it, and set `LATE_PROB` back to `0.0` in 05.
   ```
   git restore results/stream_cleaning_report.csv
   ```

### 5. Stop
```
docker compose down
```

### Results (recorded sample, Thu 26 Nov 2026, latest window 21:40-21:50 UTC = 16:40 New York time)
* **107 station complexes have a live alert** (mostly "No Scheduled Service"); 21 of them are Staten Island Railway
  stations, which are not in Part 1, so their usual ridership is unknown.
* The 86 others usually have **about 125,600 riders entering per hour** at that day and hour.
* Busiest stations with a live alert: **Times Sq-42 St** (9,829 riders per hour), 14 St-Union Sq (7,054), Fulton St (6,977),
  34 St-Herald Sq (6,876), 59 St-Columbus Circle (5,821). Full list: `results/live_alert_stations.csv`,
  figure: `results/figures/live_alert_stations.png`.
* Watermark experiment (`results/watermark_experiment.csv`, 64 micro-batches of 500 alerts in arrival order):

| Watermark | Rows dropped as too late | Late rows kept | Max open windows in memory |
|---|---|---|---|
| 30 minutes (our choice) | 0 | 10,594 | 1,743 |
| 5 minutes | 6,527 | 4,230 | 925 |

  30 minutes keeps every alert (the latest is 30 min late); 5 minutes uses about half the memory but loses 6,527 rows.

Note: the sample was recorded on US Thanksgiving, so the usual ridership of a normal Thursday is probably higher than
the real ridership of that day.

### The recorded sample
`stream_sample/alerts_sample.jsonl.gz`: 75 polls of the MTA feed on Thursday 26 Nov 2026, 20:29 to 21:40 UTC
(15:29 to 16:40 New York time, US Thanksgiving), 71 minutes of event time, 11 different feed snapshots, 16,078 messages.
Source: MTA subway alerts feed (GTFS-realtime as JSON), free, no API key, MTA developer terms of use.

### Part 1 tables used by Part 2
`part1_tables/station_profile` (usual riders per station complex, day of the week and hour) and
`part1_tables/stations` (GTFS stop ID → station complex ID): small copies of Part 1 results,
so Part 2 runs without re-running Part 1.









