# -*- coding: utf-8 -*-
"""서수 ORDER BY 정규화 — #84 하이일드 (2026-09-06). SQL 표기 변이가 정규식 가드를 우회하는 부류.

정답 케이스(컬럼명 표기)는 불변이어야 한다 — 가드가 정답을 건드리지 않는다는 회귀를 먼저 박는다.
"""
from src.runtime import pipeline as P

BASE = ("SELECT TRIM(pd_nm), crd_grd, applied_yield FROM domestic_bonds WHERE curr_cd = 'KRW' "
        "AND mat_dt >= 20260824 GROUP BY pd_no ORDER BY {ob} LIMIT 5")


def test_named_column_is_untouched():
    sql = BASE.format(ob="applied_yield DESC")
    assert P.resolve_ordinal_order_by(sql) == (sql, False)


def test_ordinal_desc_resolves_to_select_item():
    out, ok = P.resolve_ordinal_order_by(BASE.format(ob="3 DESC"))
    assert ok and "ORDER BY applied_yield DESC LIMIT 5" in out, out


def test_ordinal_two_keys_and_trim_item():
    out, ok = P.resolve_ordinal_order_by(BASE.format(ob="3 DESC, 1"))
    assert ok and "ORDER BY applied_yield DESC, TRIM(pd_nm) LIMIT 5" in out, out


def test_alias_wins_over_expression():
    sql = "SELECT pd_nm, MAX(applied_yield) AS y FROM domestic_bonds GROUP BY pd_no ORDER BY 2 DESC LIMIT 5"
    out, ok = P.resolve_ordinal_order_by(sql)
    assert ok and "ORDER BY y DESC" in out, out


def test_out_of_range_keeps_original():
    sql = BASE.format(ob="4 DESC")
    assert P.resolve_ordinal_order_by(sql) == (sql, False)


def test_union_and_subselect_are_left_alone():
    u = "SELECT pd_nm, applied_yield FROM domestic_bonds ORDER BY 2 UNION SELECT pd_nm, srfc_irt FROM domestic_bonds ORDER BY 2"
    assert P.resolve_ordinal_order_by(u) == (u, False)
    sub = "SELECT pd_nm FROM domestic_bonds WHERE applied_yield = (SELECT MAX(applied_yield) FROM domestic_bonds) ORDER BY 1"
    out, ok = P.resolve_ordinal_order_by(sub)
    assert not ok


def test_idempotent():
    once, _ = P.resolve_ordinal_order_by(BASE.format(ob="3 DESC"))
    assert P.resolve_ordinal_order_by(once) == (once, False)
