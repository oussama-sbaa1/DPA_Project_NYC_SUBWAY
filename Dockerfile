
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

WORKDIR /home/jovyan/project