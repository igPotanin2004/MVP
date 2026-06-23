from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Float, Identity, Integer, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class WeatherHourly(Base):
    __tablename__ = "weather_hourly"
    __table_args__ = (UniqueConstraint("city", "observed_at", name="uq_weather_hourly_city_observed_at"),)

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    city: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    temperature_c: Mapped[float | None] = mapped_column(Numeric(5, 2))
    humidity_pct: Mapped[float | None] = mapped_column(Numeric(5, 2))
    precipitation_mm: Mapped[float | None] = mapped_column(Numeric(6, 2))
    wind_speed_ms: Mapped[float | None] = mapped_column(Numeric(6, 2))
    pressure_hpa: Mapped[float | None] = mapped_column(Numeric(7, 2))
    source: Mapped[str | None] = mapped_column(String(64))
    collected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class BikeSnapshot(Base):
    __tablename__ = "bike_snapshots"
    __table_args__ = (
        UniqueConstraint("city", "station_key", "snapshot_time", name="uq_bike_snapshots_city_station_time"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    city_raw: Mapped[str] = mapped_column(String(128), nullable=False)
    city: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    network: Mapped[str | None] = mapped_column(String(128))
    station_id: Mapped[str | None] = mapped_column(String(128), index=True)
    station_key: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    station_name: Mapped[str | None] = mapped_column(String(255))
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    snapshot_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    snapshot_hour: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    free_bikes: Mapped[int | None] = mapped_column(Integer)
    empty_slots: Mapped[int | None] = mapped_column(Integer)
    capacity: Mapped[int | None] = mapped_column(Integer)
    occupancy: Mapped[float | None] = mapped_column(Numeric(6, 4))
    collected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    raw_payload: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class BikeWeatherHourly(Base):
    __tablename__ = "bike_weather_hourly"
    __table_args__ = (
        UniqueConstraint("city", "station_key", "snapshot_hour", name="uq_bike_weather_hourly_city_station_hour"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    city: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    station_key: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    station_name: Mapped[str | None] = mapped_column(String(255))
    network: Mapped[str | None] = mapped_column(String(128))
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    snapshot_hour: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    snapshots_in_hour: Mapped[int] = mapped_column(Integer, nullable=False)
    avg_free_bikes: Mapped[float | None] = mapped_column(Numeric(10, 4))
    avg_empty_slots: Mapped[float | None] = mapped_column(Numeric(10, 4))
    avg_capacity: Mapped[float | None] = mapped_column(Numeric(10, 4))
    avg_occupancy: Mapped[float | None] = mapped_column(Numeric(10, 4))
    min_free_bikes: Mapped[int | None] = mapped_column(Integer)
    max_free_bikes: Mapped[int | None] = mapped_column(Integer)
    temperature_c: Mapped[float | None] = mapped_column(Numeric(5, 2))
    humidity_pct: Mapped[float | None] = mapped_column(Numeric(5, 2))
    precipitation_mm: Mapped[float | None] = mapped_column(Numeric(6, 2))
    wind_speed_ms: Mapped[float | None] = mapped_column(Numeric(6, 2))
    pressure_hpa: Mapped[float | None] = mapped_column(Numeric(7, 2))
    weather_source: Mapped[str | None] = mapped_column(String(64))
    bike_last_collected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    weather_collected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
