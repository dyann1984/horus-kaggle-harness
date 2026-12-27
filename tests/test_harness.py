import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from harness import HorusHarness, parse_unit

h = HorusHarness()

def check(name, payload, expect_value, expect_verified=True):
    r = h.solve(payload)
    ok = r["verified"] == expect_verified and (
        expect_value is None or abs(r["value_si"] - expect_value) < 1e-9)
    print(f"{'PASS' if ok else 'FAIL'} {name}: answer={r['answer']} verified={r['verified']}")
    assert ok, r
    return r

# Kinetic energy: 0.5*2*3^2 = 9 J
check("kinetic_energy", {"problem": "KE", "expression": "0.5*m*v**2",
      "variables": {"m": [2, "kg"], "v": [3, "m/s"]}, "expected_unit": "J"}, 9.0)
# Force: 5 kg * 2 m/s^2 = 10 N
check("force", {"problem": "F=ma", "expression": "m*a",
      "variables": {"m": [5, "kg"], "a": [2, "m/s^2"]}, "expected_unit": "N"}, 10.0)
# Unit conversion: 36 km/h = 10 m/s ; distance in 2 h = 72 km = 72000 m
check("distance_km", {"problem": "d=vt", "expression": "v*t",
      "variables": {"v": [36, "km/h"], "t": [2, "h"]}, "expected_unit": "km"}, 72000.0)
# Ohm's law: V = I*R = 2*10 = 20 V
check("ohm", {"problem": "V=IR", "expression": "I*R",
      "variables": {"I": [2, "A"], "R": [10, "ohm"]}, "expected_unit": "V"}, 20.0)
# Dimensional mismatch must NOT verify: mass claimed as energy
check("mismatch_rejected", {"problem": "bad", "expression": "m",
      "variables": {"m": [2, "kg"]}, "expected_unit": "J"}, 2.0, expect_verified=False)
# Adding incompatible dimensions must error, not answer
r = h.solve({"problem": "bad add", "expression": "m + v",
             "variables": {"m": [2, "kg"], "v": [3, "m/s"]}, "expected_unit": "J"})
print(f"{'PASS' if r['answer'] is None else 'FAIL'} incompatible_add: limitation={r['limitation']}")
assert r["answer"] is None
# Free text without structure: explicit limitation, no invented answer
r = h.solve({"problem": "Explain thermodynamics"})
print(f"{'PASS' if r['answer'] is None else 'FAIL'} free_text_limitation")
assert r["answer"] is None and r["limitation"]
# Unit parser sanity
assert parse_unit("kg*m/s^2")[0] == parse_unit("N")[0]
assert parse_unit("J")[0] == (2, 1, -2, 0, 0, 0, 0)
print("PASS unit_parser")
print("ALL TESTS PASSED")
