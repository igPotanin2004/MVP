"""create raw and aggregate tables

Revision ID: 0001_raw_tables
Revises: None
Create Date: 2026-06-23 12:25:00
"""

from alembic import op
import sqlalchemy as sa


revision = "0001_raw_tables"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "weather_hourly",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("city", sa.String(length=64), nullable=False),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("temperature_c", sa.Numeric(5, 2), nullable=True),
        sa.Column("humidity_pct", sa.Numeric(5, 2), nullable=True),
        sa.Column("precipitation_mm", sa.Numeric(6, 2), nullable=True),
        sa.Column("wind_speed_ms", sa.Numeric(6, 2), nullable=True),
        sa.Column("pressure_hpa", sa.Numeric(7, 2), nullable=True),
        sa.Column("source", sa.String(length=64), nullable=True),
        sa.Column("collected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("city", "observed_at", name="uq_weather_hourly_city_observed_at"),
    )
    op.create_index("ix_weather_hourly_city", "weather_hourly", ["city"])
    op.create_index("ix_weather_hourly_observed_at", "weather_hourly", ["observed_at"])

    op.create_table(
        "bike_snapshots",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("city_raw", sa.String(length=128), nullable=False),
        sa.Column("city", sa.String(length=64), nullable=False),
        sa.Column("network", sa.String(length=128), nullable=True),
        sa.Column("station_id", sa.String(length=128), nullable=True),
        sa.Column("station_key", sa.String(length=128), nullable=False),
        sa.Column("station_name", sa.String(length=255), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("snapshot_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("snapshot_hour", sa.DateTime(timezone=True), nullable=False),
        sa.Column("free_bikes", sa.Integer(), nullable=True),
        sa.Column("empty_slots", sa.Integer(), nullable=True),
        sa.Column("capacity", sa.Integer(), nullable=True),
        sa.Column("occupancy", sa.Numeric(6, 4), nullable=True),
        sa.Column("collected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("raw_payload", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("city", "station_key", "snapshot_time", name="uq_bike_snapshots_city_station_time"),
    )
    op.create_index("ix_bike_snapshots_city", "bike_snapshots", ["city"])
    op.create_index("ix_bike_snapshots_station_id", "bike_snapshots", ["station_id"])
    op.create_index("ix_bike_snapshots_station_key", "bike_snapshots", ["station_key"])
    op.create_index("ix_bike_snapshots_snapshot_time", "bike_snapshots", ["snapshot_time"])
    op.create_index("ix_bike_snapshots_snapshot_hour", "bike_snapshots", ["snapshot_hour"])

    op.create_table(
        "bike_weather_hourly",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("city", sa.String(length=64), nullable=False),
        sa.Column("station_key", sa.String(length=128), nullable=False),
        sa.Column("station_name", sa.String(length=255), nullable=True),
        sa.Column("network", sa.String(length=128), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("snapshot_hour", sa.DateTime(timezone=True), nullable=False),
        sa.Column("snapshots_in_hour", sa.Integer(), nullable=False),
        sa.Column("avg_free_bikes", sa.Numeric(10, 4), nullable=True),
        sa.Column("avg_empty_slots", sa.Numeric(10, 4), nullable=True),
        sa.Column("avg_capacity", sa.Numeric(10, 4), nullable=True),
        sa.Column("avg_occupancy", sa.Numeric(10, 4), nullable=True),
        sa.Column("min_free_bikes", sa.Integer(), nullable=True),
        sa.Column("max_free_bikes", sa.Integer(), nullable=True),
        sa.Column("temperature_c", sa.Numeric(5, 2), nullable=True),
        sa.Column("humidity_pct", sa.Numeric(5, 2), nullable=True),
        sa.Column("precipitation_mm", sa.Numeric(6, 2), nullable=True),
        sa.Column("wind_speed_ms", sa.Numeric(6, 2), nullable=True),
        sa.Column("pressure_hpa", sa.Numeric(7, 2), nullable=True),
        sa.Column("weather_source", sa.String(length=64), nullable=True),
        sa.Column("bike_last_collected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("weather_collected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.UniqueConstraint("city", "station_key", "snapshot_hour", name="uq_bike_weather_hourly_city_station_hour"),
    )
    op.create_index("ix_bike_weather_hourly_city", "bike_weather_hourly", ["city"])
    op.create_index("ix_bike_weather_hourly_station_key", "bike_weather_hourly", ["station_key"])
    op.create_index("ix_bike_weather_hourly_snapshot_hour", "bike_weather_hourly", ["snapshot_hour"])


def downgrade() -> None:
    op.drop_index("ix_bike_weather_hourly_snapshot_hour", table_name="bike_weather_hourly")
    op.drop_index("ix_bike_weather_hourly_station_key", table_name="bike_weather_hourly")
    op.drop_index("ix_bike_weather_hourly_city", table_name="bike_weather_hourly")
    op.drop_table("bike_weather_hourly")

    op.drop_index("ix_bike_snapshots_snapshot_hour", table_name="bike_snapshots")
    op.drop_index("ix_bike_snapshots_snapshot_time", table_name="bike_snapshots")
    op.drop_index("ix_bike_snapshots_station_key", table_name="bike_snapshots")
    op.drop_index("ix_bike_snapshots_station_id", table_name="bike_snapshots")
    op.drop_index("ix_bike_snapshots_city", table_name="bike_snapshots")
    op.drop_table("bike_snapshots")

    op.drop_index("ix_weather_hourly_observed_at", table_name="weather_hourly")
    op.drop_index("ix_weather_hourly_city", table_name="weather_hourly")
    op.drop_table("weather_hourly")
