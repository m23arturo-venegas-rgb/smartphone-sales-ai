import dataclasses

import pandas as pd
import pytest

from ml.config import SOURCES
from ml.etl.pipeline import Lineage, aggregate_monthly, clean, extract
from ml.etl.schema import SchemaError, normalize_brand, resolve_columns, to_canonical


def _raw(rows):
    return to_canonical(pd.DataFrame(rows)).assign(source_file="t.csv")


def test_resolve_spanish_and_english_headers():
    m = resolve_columns(["Fecha", "Marca", "Modelo", "Cantidad", "Precio Unitario"])
    assert m == {"Fecha": "sale_date", "Marca": "brand", "Modelo": "model", "Cantidad": "units",
                 "Precio Unitario": "unit_price"}
    assert resolve_columns(["date", "Brand", "model", "Units Sold"])["Units Sold"] == "units"


def test_missing_required_column_raises():
    with pytest.raises(SchemaError, match="units"):
        resolve_columns(["Fecha", "Marca", "Modelo"])


def test_explicit_mapping_has_priority():
    m = resolve_columns(["F", "Fabricante", "Equipo", "Pzas"],
                        {"F": "sale_date", "Equipo": "model", "Pzas": "units"})
    assert m["Equipo"] == "model" and m["Fabricante"] == "brand"


@pytest.mark.parametrize("raw,expected", [("  SAMSUNG  ", "Samsung"), ("iphone", "Apple"), ("oppo", "OPPO"),
                                          ("vivo", "vivo"), ("redmi", "Xiaomi"), ("Nokia", "Nokia")])
def test_normalize_brand(raw, expected):
    assert normalize_brand(raw) == expected


def test_clean_rejects_bad_rows_and_keeps_traceability():
    df = _raw([
        {"Fecha": "2024-01-05", "Marca": "Samsung", "Modelo": "A15", "Cantidad": "1", "Importe": "4000"},
        {"Fecha": "2024-01-05", "Marca": "Samsung", "Modelo": "A15", "Cantidad": "1", "Importe": "4000"},  # dup
        {"Fecha": "2024-01-06", "Marca": "Apple", "Modelo": None, "Cantidad": "1"},  # sin modelo
        {"Fecha": "no-fecha", "Marca": "Apple", "Modelo": "iPhone 15", "Cantidad": "1"},  # fecha inválida
        {"Fecha": "2024-01-07", "Marca": "Apple", "Modelo": "iPhone 15", "Cantidad": "-1"},  # devolución
        {"Fecha": "2024-01-08", "Marca": "Apple", "Modelo": "iPhone 15", "Cantidad": "500"},  # atípico
        {"Fecha": "2024-01-09", "Marca": "apple ", "Modelo": "iPhone 15", "Cantidad": "2", "Importe": "40000"},
    ])
    lin = Lineage("demo", "SYNTHETIC_DEMO")
    out, rejected, q = clean(df, SOURCES["demo"], lin)
    assert len(out) == 2
    assert set(rejected["reject_reason"]) == {"duplicado_exacto", "campo_obligatorio_faltante_o_invalido",
                                              "devolucion_o_unidades_no_positivas", "atipico_unidades_mayor_a_20"}
    assert set(out["brand"]) == {"Samsung", "Apple"}
    assert out.loc[out["brand"] == "Apple", "unit_price"].iat[0] == 20000  # derivado de importe/unidades
    assert [s["step"] for s in lin.steps][:2] == ["deduplicate", "validate_required"]
    assert (out["data_origin"] == "SYNTHETIC_DEMO").all()


def test_origin_mismatch_is_rejected():
    df = _raw([{"Fecha": "2024-01-05", "Marca": "Samsung", "Modelo": "A15", "Cantidad": "1",
                "Origen_Dato": "SYNTHETIC_DEMO"}])
    with pytest.raises(SchemaError, match="No se mezclan"):
        clean(df, SOURCES["pos"], Lineage("pos", "POS_REAL"))


def test_monthly_aggregation_zero_fill_and_discontinuation():
    tx = pd.DataFrame({
        "sale_date": pd.to_datetime(["2024-01-10", "2024-03-02", "2024-03-20", "2024-01-15", "2024-08-01"]),
        "brand": ["A", "A", "A", "B", "C"], "model": ["a1", "a1", "a1", "b1", "c1"], "units": [1, 2, 1, 3, 1],
        "unit_price": [10.0, 10.0, 12.0, 5.0, 7.0], "promotion": ["NO"] * 5, "segment": ["media"] * 5,
    })
    m = aggregate_monthly(tx, inactive_after=3)
    a = m[m["model"] == "a1"].set_index("period")["units"]
    # a1: ene=1, feb=0 (dentro de la vida activa), mar=3; termina en mar (último dato global: ago, 5 meses -> retirado)
    assert a.tolist() == [1, 0, 3]
    # b1 solo vendió en enero: no se rellena hasta agosto
    assert len(m[m["model"] == "b1"]) == 1
    # c1 vendió en el último mes: vigente
    assert m[m["model"] == "c1"]["period"].max() == pd.Timestamp("2024-08-01")


def test_run_etl_on_synthetic_detects_injected_issues(etl_result, demo_source):
    q = etl_result.quality
    assert q["data_origin"] == "SYNTHETIC_DEMO" and q["is_real_data"] is False
    assert q["duplicates_removed"] > 0 and q["returns_excluded"] > 0
    assert q["outliers_excluded"] == 3
    assert q["n_brands"] == 8
    assert (demo_source.curated_dir / "monthly_sales.parquet").exists()
    assert (demo_source.processed_dir / "lineage.json").exists()
    m = etl_result.monthly
    assert not m.duplicated(["period", "brand", "model"]).any()
    assert (m["units"] >= 0).all()


def test_extract_reads_excel_with_mapping(tmp_path):
    pd.DataFrame({"Dia": ["2024-02-01"], "Fab": ["Motorola"], "Equipo": ["Moto G54"], "Pzas": [2]}).to_excel(
        tmp_path / "pos.xlsx", index=False)
    (tmp_path / "column_mapping.json").write_text(
        '{"Dia": "sale_date", "Fab": "brand", "Equipo": "model", "Pzas": "units"}', encoding="utf-8")
    df, files = extract(tmp_path)
    assert files[0].name == "pos.xlsx" and df.loc[0, "model"] == "Moto G54"


def test_pos_source_is_separate_from_demo(tmp_path):
    pos = dataclasses.replace(SOURCES["pos"], raw_dir=tmp_path, data_root=tmp_path / "d")
    assert pos.curated_dir != SOURCES["demo"].curated_dir and pos.is_real_data
