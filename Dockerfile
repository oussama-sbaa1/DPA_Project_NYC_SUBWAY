
# choose a base image
# see https://quay.io/organization/jupyter for some options
FROM jupyter/pyspark-notebook:spark-3.5.0

# remove pre-existing work directory
RUN rmdir /home/jovyan/work

# Part 2: Python library used by our producer to send messages to Kafka
RUN pip install --no-cache-dir confluent-kafka==2.6.0

# Part 2: download the Spark-Kafka connector once, when the image is built
RUN echo "from pyspark.sql import SparkSession; SparkSession.builder.getOrCreate().stop()" > /tmp/warmup.py \
 && spark-submit --packages org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.0 /tmp/warmup.py \
 && rm /tmp/warmup.py

# Part 3: download GraphFrames once, when the image is built (same version as in the TP)
RUN echo "from pyspark.sql import SparkSession; SparkSession.builder.getOrCreate().stop()" > /tmp/warmup_graph.py \
 && spark-submit --packages graphframes:graphframes:0.8.4-spark3.5-s_2.12 /tmp/warmup_graph.py \
 && rm /tmp/warmup_graph.py

WORKDIR /home/jovyan/project