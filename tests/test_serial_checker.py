# -*- coding: utf-8 -*-
# SPDX-FileCopyrightText: 2026 3spC0d3x <https://github.com/3spC0d3x>
# SPDX-License-Identifier: LicenseRef-3spC0d3x-All-Rights-Reserved
# GHOST//IDE · HWID — obra original de 3spC0d3x (ver LICENSE).
"""Pruebas de la lógica de HWID con datos INVENTADOS (nunca lee el hardware real).

Ejecutar:  python -m unittest discover -s tests -v
"""
import copy
import hashlib
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import serial_checker as sc  # noqa: E402


def lectura():
    """Equipo ficticio: los valores no corresponden a ningún PC real."""
    return {
        "CPU_ProcessorId": "CPU-FAKE-0001",
        "BaseBoard_Serial": "BOARD-FAKE-0002",
        "BIOS_Serial": "BIOS-FAKE-0003",
        "SMBIOS_UUID": "00000000-1111-2222-3333-444444444444",
        "MachineGuid": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
        "Disk_Serials": ["DISK-A", "DISK-B"],
        "MAC_Addresses": ["00:11:22:33:44:55"],
        "Disk_Details": [{"serial": "DISK-A", "model": "Disco A", "size_gb": 1000},
                         {"serial": "DISK-B", "model": "Disco B", "size_gb": 500}],
        "MAC_Details": [{"mac": "00:11:22:33:44:55", "name": "Red", "conn": "Ethernet"}],
    }


class Huella(unittest.TestCase):
    def test_formula_hwid_sin_cambios(self):
        # La fórmula NO debe cambiar: si cambia, todas las licencias ya emitidas dejarían de valer.
        info = lectura()
        stable = "|".join([info["CPU_ProcessorId"], info["BaseBoard_Serial"],
                           info["SMBIOS_UUID"], info["MachineGuid"]])
        full = "|".join([stable, "DISK-A", "DISK-B", "00:11:22:33:44:55"])
        h = sc.build_hwids(info)
        self.assertEqual(h["HWID_stable"], hashlib.sha256(stable.encode()).hexdigest())
        self.assertEqual(h["HWID_full"], hashlib.sha256(full.encode()).hexdigest())

    def test_bios_no_entra_en_el_hwid(self):
        a, b = lectura(), lectura()
        b["BIOS_Serial"] = "OTRA-BIOS"
        self.assertEqual(sc.build_hwids(a), sc.build_hwids(b))

    def test_disco_cambia_full_pero_no_stable(self):
        a, b = lectura(), lectura()
        b["Disk_Serials"] = ["DISK-A", "DISK-C"]
        ha, hb = sc.build_hwids(a), sc.build_hwids(b)
        self.assertEqual(ha["HWID_stable"], hb["HWID_stable"])
        self.assertNotEqual(ha["HWID_full"], hb["HWID_full"])

    def test_campos_vacios_se_ignoran(self):
        self.assertEqual(sc.sha256(["", ""]), "")
        self.assertEqual(sc.sha256(["x", ""]), sc.sha256(["x"]))


class Etiquetas(unittest.TestCase):
    def test_disk_label(self):
        self.assertEqual(sc.disk_label({"model": "Samsung SSD 970 EVO Plus", "size_gb": 1000}),
                         "Samsung SSD 970 EVO Plus · 1 TB")
        self.assertEqual(sc.disk_label({"model": "", "size_gb": 0}), "Disco")

    def test_mac_label(self):
        self.assertEqual(sc.mac_label({"name": "Intel(R) Ethernet Connection I219-V", "conn": "Ethernet"}),
                         "Ethernet · Intel Ethernet I219-V")
        self.assertEqual(sc.mac_label({}), "Adaptador")


class Registro(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="hwid-test-")
        self.path = os.path.join(self.dir, "hwid_registro.json")

    def check(self, info, accept=False):
        return sc.check_registro(info, sc.build_hwids(info), path=self.path, accept=accept)

    def test_primera_vez_guarda(self):
        r = self.check(lectura())
        self.assertEqual(r["mode"], "new")
        self.assertTrue(r["saved"])
        self.assertTrue(os.path.exists(self.path))

    def test_igual_es_same_y_conserva_first_saved(self):
        self.check(lectura())
        first = sc.load_registro(self.path)["first_saved"]
        r = self.check(lectura())
        self.assertEqual(r["mode"], "same")
        self.assertEqual(r["n_changed"], 0)
        self.assertEqual(sc.load_registro(self.path)["first_saved"], first)

    def test_cambio_parcial_no_sobrescribe_hasta_aceptar(self):
        base = lectura()
        self.check(base)
        nueva = copy.deepcopy(base)
        nueva["Disk_Serials"] = ["DISK-A", "DISK-C"]
        nueva["Disk_Details"][1]["serial"] = "DISK-C"
        r = self.check(nueva)
        self.assertEqual(r["mode"], "partial")
        self.assertFalse(r["saved"])
        self.assertEqual(r["disks"]["DISK-C"], "changed")
        self.assertEqual(r["disks"]["DISK-A"], "kept")
        self.assertEqual([d["serial"] for d in r["removed_disks"]], ["DISK-B"])
        self.assertEqual(r["hwids"]["HWID_stable"], "kept")
        self.assertEqual(r["hwids"]["HWID_full"], "changed")
        # el registro sigue siendo el antiguo
        self.assertEqual(sc.load_registro(self.path)["info"]["Disk_Serials"], ["DISK-A", "DISK-B"])
        # al aceptar se fija la lectura nueva
        self.assertTrue(self.check(nueva, accept=True)["saved"])
        self.assertEqual(sc.load_registro(self.path)["info"]["Disk_Serials"], ["DISK-A", "DISK-C"])

    def test_todo_distinto_es_changed(self):
        self.check(lectura())
        otra = {k: (v.replace("FAKE", "OTRO") if isinstance(v, str) else v) for k, v in lectura().items()}
        otra.update(SMBIOS_UUID="x", MachineGuid="y", Disk_Serials=["Z"], MAC_Addresses=["FF:FF:FF:FF:FF:FF"],
                    Disk_Details=[], MAC_Details=[])
        self.assertEqual(self.check(otra)["mode"], "changed")

    def test_mac_sin_distinguir_mayusculas(self):
        self.check(lectura())
        b = lectura()
        b["MAC_Addresses"] = ["00:11:22:33:44:55".lower()]
        self.assertEqual(self.check(b)["macs"]["00:11:22:33:44:55"], "same")

    def test_registro_corrupto_se_trata_como_nuevo(self):
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.write("{no es json")
        self.assertIsNone(sc.load_registro(self.path))
        self.assertEqual(self.check(lectura())["mode"], "new")


if __name__ == "__main__":
    unittest.main()
