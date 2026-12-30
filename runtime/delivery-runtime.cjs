"use strict";

// scripts/delivery-runtime.ts
var import_node_fs = require("node:fs");

// data/process-master-data.json
var process_master_data_default = {
  version: 2,
  transferBatchQuantities: {
    drilling: 100
  },
  source: {
    kind: "one-time-foundation",
    files: [
      "Makine Kodlama Standart\u0131 (1).xlsx",
      "Delme ve \xC7apak alma Parametre bilgileri (1).xlsx"
    ],
    calculatedOnce: "GKM vardiyal\u0131k kapasiteleri kaynak \xE7al\u0131\u015Fma kitab\u0131ndan bir kez hesapland\u0131 ve yaln\u0131zca sonu\xE7 adetleri sakland\u0131."
  },
  machineCodeStandard: [
    {
      processGroup: "AZDIRMA",
      prefix: "HB",
      meaning: "Hobbing",
      example: "HB-01"
    },
    {
      processGroup: "BASIN\xC7LI YIKAMA",
      prefix: "W",
      meaning: "Washing",
      example: "W-01"
    },
    {
      processGroup: "CNC D\u0130K \u0130\u015ELEM",
      prefix: "MC",
      meaning: "Machining Center",
      example: "MC-01"
    },
    {
      processGroup: "CNC TORNA",
      prefix: "C",
      meaning: "CNC Turning Center",
      example: "C-01"
    },
    {
      processGroup: "\xC7AP TA\u015ELAMA",
      prefix: "CG",
      meaning: "Cylindrical Grinding",
      example: "CG-01"
    },
    {
      processGroup: "\xC7APAK ALMA",
      prefix: "B",
      meaning: "Deburring / Burr Removal",
      example: "B-01"
    },
    {
      processGroup: "DELME",
      prefix: "D",
      meaning: "Drilling",
      example: "D-01"
    },
    {
      processGroup: "DO\u011ERULTMA",
      prefix: "ST",
      meaning: "Straightening",
      example: "ST-01"
    },
    {
      processGroup: "EDDY CURRENT",
      prefix: "EC",
      meaning: "Eddy Current",
      example: "EC-01"
    },
    {
      processGroup: "EZME",
      prefix: "BR",
      meaning: "Burnishing",
      example: "BR-01"
    },
    {
      processGroup: "F\u0130LTRE \xC7AKMA",
      prefix: "FP",
      meaning: "Filter Press / Fitting",
      example: "FP-01"
    },
    {
      processGroup: "F\u0130NAL KONTROL",
      prefix: "FI",
      meaning: "Final Inspection",
      example: "FI-01"
    },
    {
      processGroup: "FORM TA\u015ELAMA",
      prefix: "FG",
      meaning: "Form Grinding",
      example: "FG-01"
    },
    {
      processGroup: "FREZE",
      prefix: "M",
      meaning: "Milling",
      example: "M-01"
    },
    {
      processGroup: "G\xD6Z KONTROL",
      prefix: "V",
      meaning: "Visual Inspection",
      example: "V-01"
    },
    {
      processGroup: "GTM",
      prefix: "GTM",
      meaning: "Mevcut \xF6zel proses / makine grubu kodu",
      example: "GTM-01"
    },
    {
      processGroup: "HONLAMA",
      prefix: "H",
      meaning: "Honing",
      example: "H-01"
    },
    {
      processGroup: "\xD6L\xC7ME",
      prefix: "ME",
      meaning: "Measurement",
      example: "ME-01"
    },
    {
      processGroup: "TA\u015ELAMA",
      prefix: "G",
      meaning: "Grinding",
      example: "G-01"
    },
    {
      processGroup: "TESTERE-KESME",
      prefix: "SC",
      meaning: "Saw Cutting",
      example: "SC-01"
    },
    {
      processGroup: "TORNA",
      prefix: "L",
      meaning: "Lathe",
      example: "L-01"
    },
    {
      processGroup: "TORNA-SERT",
      prefix: "HT",
      meaning: "Hard Turning",
      example: "HT-01"
    }
  ],
  resources: [
    {
      id: "C-01",
      sourceProgramId: "C-01",
      erpWorkCenterCode: "01-16-02-002",
      name: "1-CITIZEN (Cincom)",
      operationCode: "010",
      operationName: "CNC TORNA",
      process: "turning",
      active: true,
      defaultShifts: 3
    },
    {
      id: "C-02",
      sourceProgramId: "C-02",
      erpWorkCenterCode: "01-16-02-003",
      name: "2-CITIZEN (Cincom)",
      operationCode: "010",
      operationName: "CNC TORNA",
      process: "turning",
      active: true,
      defaultShifts: 3
    },
    {
      id: "C-03",
      sourceProgramId: "C-03",
      erpWorkCenterCode: "01-16-02-004",
      name: "3-CITIZEN (Cincom)",
      operationCode: "010",
      operationName: "CNC TORNA",
      process: "turning",
      active: true,
      defaultShifts: 3
    },
    {
      id: "C-04",
      sourceProgramId: "C-04",
      erpWorkCenterCode: "01-16-02-005",
      name: "4-CITIZEN (Cincom)",
      operationCode: "010",
      operationName: "CNC TORNA",
      process: "turning",
      active: true,
      defaultShifts: 3
    },
    {
      id: "C-05",
      sourceProgramId: "C-05",
      erpWorkCenterCode: "01-16-02-006",
      name: "5-CITIZEN (Cincom)",
      operationCode: "010",
      operationName: "CNC TORNA",
      process: "turning",
      active: true,
      defaultShifts: 3
    },
    {
      id: "C-06",
      sourceProgramId: "C-06",
      erpWorkCenterCode: "01-16-02-007",
      name: "6-CITIZEN (Cincom)",
      operationCode: "010",
      operationName: "CNC TORNA",
      process: "turning",
      active: true,
      defaultShifts: 3
    },
    {
      id: "C-07",
      sourceProgramId: "C-07",
      erpWorkCenterCode: "01-16-02-008",
      name: "7-CITIZEN (Cincom)",
      operationCode: "010",
      operationName: "CNC TORNA",
      process: "turning",
      active: true,
      defaultShifts: 3
    },
    {
      id: "C-08",
      sourceProgramId: "C-08",
      erpWorkCenterCode: "01-16-02-010",
      name: "DOOSAN PUMA",
      operationCode: "010",
      operationName: "CNC TORNA",
      process: "turning",
      active: true,
      defaultShifts: 3
    },
    {
      id: "C-09",
      sourceProgramId: "C-09",
      erpWorkCenterCode: "01-10-02-005",
      name: "INDEX MS 32-1",
      operationCode: "010",
      operationName: "CNC TORNA",
      process: "turning",
      active: true,
      defaultShifts: 3
    },
    {
      id: "C-10",
      sourceProgramId: "C-10",
      erpWorkCenterCode: "01-16-02-009",
      name: "NOMURADS",
      operationCode: "010",
      operationName: "CNC TORNA",
      process: "turning",
      active: true,
      defaultShifts: 3
    },
    {
      id: "C-11",
      sourceProgramId: "C-11",
      erpWorkCenterCode: "01-13-02-006",
      name: "1-MIYANO ABX-64TH2",
      operationCode: "010",
      operationName: "CNC TORNA",
      process: "turning",
      active: true,
      defaultShifts: 3
    },
    {
      id: "C-12",
      sourceProgramId: "C-12",
      erpWorkCenterCode: "01-13-02-007",
      name: "2-MIYANO ABX-64TH2",
      operationCode: "010",
      operationName: "CNC TORNA",
      process: "turning",
      active: true,
      defaultShifts: 3
    },
    {
      id: "C-13",
      sourceProgramId: "C-13",
      erpWorkCenterCode: "01-20-02-002",
      name: "CITIZEN M32-2",
      operationCode: "010",
      operationName: "CNC TORNA",
      process: "turning",
      active: true,
      defaultShifts: 3
    },
    {
      id: "C-14",
      sourceProgramId: "C-14",
      erpWorkCenterCode: "01-20-02-001",
      name: "CITIZEN M32-1",
      operationCode: "010",
      operationName: "CNC TORNA",
      process: "turning",
      active: true,
      defaultShifts: 3
    },
    {
      id: "C-15",
      sourceProgramId: "C-15",
      erpWorkCenterCode: "01-20-02-003",
      name: "CITIZEN M32-3",
      operationCode: "010",
      operationName: "CNC TORNA",
      process: "turning",
      active: true,
      defaultShifts: 3
    },
    {
      id: "C-16",
      sourceProgramId: "C-16",
      erpWorkCenterCode: "Fason-1",
      name: "BENTRO",
      operationCode: "010",
      operationName: "CNC TORNA",
      process: "turning",
      active: true,
      defaultShifts: 3
    },
    {
      id: "C-17",
      sourceProgramId: "C-17",
      erpWorkCenterCode: "Fason-2",
      name: "YALIN OTO",
      operationCode: "010",
      operationName: "CNC TORNA",
      process: "turning",
      active: true,
      defaultShifts: 3
    },
    {
      id: "D-01",
      sourceProgramId: "D-01",
      erpWorkCenterCode: "01-16-09-003",
      name: "TBT SL250-4 SELSA",
      operationCode: "040",
      operationName: "DELME",
      process: "drilling",
      active: true,
      defaultShifts: 3
    },
    {
      id: "D-02",
      sourceProgramId: "D-02",
      erpWorkCenterCode: "01-16-09-002",
      name: "TBT SL200-2 SELSA",
      operationCode: "040",
      operationName: "DELME",
      process: "drilling",
      active: true,
      defaultShifts: 3
    },
    {
      id: "B-01-S1",
      sourceProgramId: "B-01 / S1",
      erpWorkCenterCode: "01-16-10-002",
      name: "1.\u0130stasyon/\xC7APAK ALMA MAK\u0130NES\u0130 SELSA - 2",
      operationCode: "060",
      operationName: "\xC7APAK ALMA",
      process: "deburring",
      active: true,
      defaultShifts: 3
    },
    {
      id: "B-01-S2",
      sourceProgramId: "B-01 / S2",
      erpWorkCenterCode: "01-16-10-002",
      name: "2.\u0130stasyon/\xC7APAK ALMA MAK\u0130NES\u0130 SELSA - 2",
      operationCode: "060",
      operationName: "\xC7APAK ALMA",
      process: "deburring",
      active: true,
      defaultShifts: 3
    },
    {
      id: "V-01",
      sourceProgramId: "V-01",
      erpWorkCenterCode: "01-21-16-001",
      name: "GKM-1 TEKNOSKOP",
      operationCode: "290",
      operationName: "G\xD6Z KONTROL",
      process: "gkm",
      active: true,
      defaultShifts: 3
    },
    {
      id: "V-02",
      sourceProgramId: "V-02",
      erpWorkCenterCode: "01-21-16-002",
      name: "GKM-2 TEKNOSKOP",
      operationCode: "290",
      operationName: "G\xD6Z KONTROL",
      process: "gkm",
      active: true,
      defaultShifts: 3
    },
    {
      id: "V-03",
      sourceProgramId: "V-03",
      erpWorkCenterCode: "01-21-16-003",
      name: "GKM-3 TEKNOSKOP",
      operationCode: "290",
      operationName: "G\xD6Z KONTROL",
      process: "gkm",
      active: true,
      defaultShifts: 3
    },
    {
      id: "V-04",
      sourceProgramId: "V-04",
      erpWorkCenterCode: "01-21-16-004",
      name: "GKM-4 TEKNOSKOP",
      operationCode: "290",
      operationName: "G\xD6Z KONTROL",
      process: "gkm",
      active: true,
      defaultShifts: 3
    },
    {
      id: "V-05",
      sourceProgramId: "V-05",
      erpWorkCenterCode: "01-21-16-005",
      name: "GKM-5 TEKNOSKOP",
      operationCode: "290",
      operationName: "G\xD6Z KONTROL",
      process: "gkm",
      active: true,
      defaultShifts: 3
    },
    {
      id: "V-06",
      sourceProgramId: "V-06",
      erpWorkCenterCode: "01-21-16-006",
      name: "GKM-6 TEKNOSKOP",
      operationCode: "290",
      operationName: "G\xD6Z KONTROL",
      process: "gkm",
      active: true,
      defaultShifts: 3
    },
    {
      id: "V-07",
      sourceProgramId: "V-07",
      erpWorkCenterCode: "01-21-16-007",
      name: "GKM-7 TEKNOSKOP",
      operationCode: "290",
      operationName: "G\xD6Z KONTROL",
      process: "gkm",
      active: true,
      defaultShifts: 3
    },
    {
      id: "V-08",
      sourceProgramId: "V-08",
      erpWorkCenterCode: "01-21-16-008",
      name: "GKM-8 TEKNOSKOP",
      operationCode: "290",
      operationName: "G\xD6Z KONTROL",
      process: "gkm",
      active: true,
      defaultShifts: 3
    },
    {
      id: "V-09",
      sourceProgramId: "V-09",
      erpWorkCenterCode: "01-21-16-011",
      name: "VISION TEKNOSKOP",
      operationCode: "290",
      operationName: "G\xD6Z KONTROL",
      process: "gkm",
      active: true,
      defaultShifts: 3
    }
  ],
  products: [
    {
      product: "R902200287",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,0",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 793
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1428,
            "V-02": 1428,
            "V-03": 1428,
            "V-04": 1428,
            "V-05": 1428,
            "V-06": 1428,
            "V-07": 1428,
            "V-08": 1428,
            "V-09": 1428
          }
        }
      ]
    },
    {
      product: "R902375400",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,2",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 659
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1071,
            "V-02": 1071,
            "V-03": 1071,
            "V-04": 1071,
            "V-05": 1071,
            "V-06": 1071,
            "V-07": 1071,
            "V-08": 1071,
            "V-09": 1071
          }
        }
      ]
    },
    {
      product: "R902719052",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,0",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 793
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1428,
            "V-02": 1428,
            "V-03": 1428,
            "V-04": 1428,
            "V-05": 1428,
            "V-06": 1428,
            "V-07": 1428,
            "V-08": 1428,
            "V-09": 1428
          }
        }
      ]
    },
    {
      product: "R902719076",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD82,5",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 1586
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1428,
            "V-02": 1428,
            "V-03": 1428,
            "V-04": 1428,
            "V-05": 1428,
            "V-06": 1428,
            "V-07": 1428,
            "V-08": 1428,
            "V-09": 1428
          }
        }
      ]
    },
    {
      product: "R902719738",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,0",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 1557
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1127,
            "V-02": 1127,
            "V-03": 1127,
            "V-04": 1127,
            "V-05": 1127,
            "V-06": 1127,
            "V-07": 1127,
            "V-08": 1127,
            "V-09": 1127
          }
        }
      ]
    },
    {
      product: "R902719739",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,2",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 1190
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1127,
            "V-02": 1127,
            "V-03": 1127,
            "V-04": 1127,
            "V-05": 1127,
            "V-06": 1127,
            "V-07": 1127,
            "V-08": 1127,
            "V-09": 1127
          }
        }
      ]
    },
    {
      product: "R902719740",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,5",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 680
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 714,
            "V-02": 714,
            "V-03": 714,
            "V-04": 714,
            "V-05": 714,
            "V-06": 714,
            "V-07": 714,
            "V-08": 714,
            "V-09": 714
          }
        }
      ]
    },
    {
      product: "R902719741",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD84,0",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 1224
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1071,
            "V-02": 1071,
            "V-03": 1071,
            "V-04": 1071,
            "V-05": 1071,
            "V-06": 1071,
            "V-07": 1071,
            "V-08": 1071,
            "V-09": 1071
          }
        }
      ]
    },
    {
      product: "R902719742",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD84,5",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 1098
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 856,
            "V-02": 856,
            "V-03": 856,
            "V-04": 856,
            "V-05": 856,
            "V-06": 856,
            "V-07": 856,
            "V-08": 856,
            "V-09": 856
          }
        }
      ]
    },
    {
      product: "R902719743",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD82,5",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 1586
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1428,
            "V-02": 1428,
            "V-03": 1428,
            "V-04": 1428,
            "V-05": 1428,
            "V-06": 1428,
            "V-07": 1428,
            "V-08": 1428,
            "V-09": 1428
          }
        }
      ]
    },
    {
      product: "R902719762",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD82,5",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 1586
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1428,
            "V-02": 1428,
            "V-03": 1428,
            "V-04": 1428,
            "V-05": 1428,
            "V-06": 1428,
            "V-07": 1428,
            "V-08": 1428,
            "V-09": 1428
          }
        }
      ]
    },
    {
      product: "R902719763",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD82,5",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 680
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1428,
            "V-02": 1428,
            "V-03": 1428,
            "V-04": 1428,
            "V-05": 1428,
            "V-06": 1428,
            "V-07": 1428,
            "V-08": 1428,
            "V-09": 1428
          }
        }
      ]
    },
    {
      product: "R902719764",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD82,5",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 612
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1127,
            "V-02": 1127,
            "V-03": 1127,
            "V-04": 1127,
            "V-05": 1127,
            "V-06": 1127,
            "V-07": 1127,
            "V-08": 1127,
            "V-09": 1127
          }
        }
      ]
    },
    {
      product: "R902719765",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,5",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 612
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1127,
            "V-02": 1127,
            "V-03": 1127,
            "V-04": 1127,
            "V-05": 1127,
            "V-06": 1127,
            "V-07": 1127,
            "V-08": 1127,
            "V-09": 1127
          }
        }
      ]
    },
    {
      product: "R902719766",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,5",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 669
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1071,
            "V-02": 1071,
            "V-03": 1071,
            "V-04": 1071,
            "V-05": 1071,
            "V-06": 1071,
            "V-07": 1071,
            "V-08": 1071,
            "V-09": 1071
          }
        }
      ]
    },
    {
      product: "R902719767",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,5",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 522
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 856,
            "V-02": 856,
            "V-03": 856,
            "V-04": 856,
            "V-05": 856,
            "V-06": 856,
            "V-07": 856,
            "V-08": 856,
            "V-09": 856
          }
        }
      ]
    },
    {
      product: "R902719768",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD84,5",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 1098
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 856,
            "V-02": 856,
            "V-03": 856,
            "V-04": 856,
            "V-05": 856,
            "V-06": 856,
            "V-07": 856,
            "V-08": 856,
            "V-09": 856
          }
        }
      ]
    },
    {
      product: "R902719812",
      family: "piston",
      route: [
        "turning",
        "gkm"
      ],
      processes: [
        {
          process: "gkm",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1428,
            "V-02": 1428,
            "V-03": 1428,
            "V-04": 1428,
            "V-05": 1428,
            "V-06": 1428,
            "V-07": 1428,
            "V-08": 1428,
            "V-09": 1428
          }
        }
      ]
    },
    {
      product: "R902725682",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD82,3",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 1586
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1428,
            "V-02": 1428,
            "V-03": 1428,
            "V-04": 1428,
            "V-05": 1428,
            "V-06": 1428,
            "V-07": 1428,
            "V-08": 1428,
            "V-09": 1428
          }
        }
      ]
    },
    {
      product: "R902729695",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,5",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 659
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1071,
            "V-02": 1071,
            "V-03": 1071,
            "V-04": 1071,
            "V-05": 1071,
            "V-06": 1071,
            "V-07": 1071,
            "V-08": 1071,
            "V-09": 1071
          }
        }
      ]
    },
    {
      product: "R902729941",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD84,0",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 1224
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 856,
            "V-02": 856,
            "V-03": 856,
            "V-04": 856,
            "V-05": 856,
            "V-06": 856,
            "V-07": 856,
            "V-08": 856,
            "V-09": 856
          }
        }
      ]
    },
    {
      product: "R902744004",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD84,5",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 1098
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 856,
            "V-02": 856,
            "V-03": 856,
            "V-04": 856,
            "V-05": 856,
            "V-06": 856,
            "V-07": 856,
            "V-08": 856,
            "V-09": 856
          }
        }
      ]
    },
    {
      product: "R902745116",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,0",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1557,
            "D-02": 778
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1298,
            "B-01-S2": 1298
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1127,
            "V-02": 1127,
            "V-03": 1127,
            "V-04": 1127,
            "V-05": 1127,
            "V-06": 1127,
            "V-07": 1127,
            "V-08": 1127,
            "V-09": 1127
          }
        }
      ]
    },
    {
      product: "R902745117",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,5",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1318,
            "D-02": 659
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1224,
            "B-01-S2": 1224
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1071,
            "V-02": 1071,
            "V-03": 1071,
            "V-04": 1071,
            "V-05": 1071,
            "V-06": 1071,
            "V-07": 1071,
            "V-08": 1071,
            "V-09": 1071
          }
        }
      ]
    },
    {
      product: "R902745119",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,0",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1428,
            "D-02": 714
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1298,
            "B-01-S2": 1298
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1127,
            "V-02": 1127,
            "V-03": 1127,
            "V-04": 1127,
            "V-05": 1127,
            "V-06": 1127,
            "V-07": 1127,
            "V-08": 1127,
            "V-09": 1127
          }
        }
      ]
    },
    {
      product: "R902745121",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,0",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1404,
            "D-02": 702
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1298,
            "B-01-S2": 1298
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1127,
            "V-02": 1127,
            "V-03": 1127,
            "V-04": 1127,
            "V-05": 1127,
            "V-06": 1127,
            "V-07": 1127,
            "V-08": 1127,
            "V-09": 1127
          }
        }
      ]
    },
    {
      product: "R902745123",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,5",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1477,
            "D-02": 738
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1338,
            "B-01-S2": 1338
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1071,
            "V-02": 1071,
            "V-03": 1071,
            "V-04": 1071,
            "V-05": 1071,
            "V-06": 1071,
            "V-07": 1071,
            "V-08": 1071,
            "V-09": 1071
          }
        }
      ]
    },
    {
      product: "R902745127",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD82,3",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1822,
            "D-02": 911
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1338,
            "B-01-S2": 1338
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1428,
            "V-02": 1428,
            "V-03": 1428,
            "V-04": 1428,
            "V-05": 1428,
            "V-06": 1428,
            "V-07": 1428,
            "V-08": 1428,
            "V-09": 1428
          }
        }
      ]
    },
    {
      product: "R902745129",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD82,3",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1730,
            "D-02": 865
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1338,
            "B-01-S2": 1338
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1428,
            "V-02": 1428,
            "V-03": 1428,
            "V-04": 1428,
            "V-05": 1428,
            "V-06": 1428,
            "V-07": 1428,
            "V-08": 1428,
            "V-09": 1428
          }
        }
      ]
    },
    {
      product: "R902745131",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD82,3",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1713,
            "D-02": 856
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1190,
            "B-01-S2": 1190
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1428,
            "V-02": 1428,
            "V-03": 1428,
            "V-04": 1428,
            "V-05": 1428,
            "V-06": 1428,
            "V-07": 1428,
            "V-08": 1428,
            "V-09": 1428
          }
        }
      ]
    },
    {
      product: "R902745133",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD82,8",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1713,
            "D-02": 856
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1530,
            "B-01-S2": 1530
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1260,
            "V-02": 1260,
            "V-03": 1260,
            "V-04": 1260,
            "V-05": 1260,
            "V-06": 1260,
            "V-07": 1260,
            "V-08": 1260,
            "V-09": 1260
          }
        }
      ]
    },
    {
      product: "R902745135",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD82,8",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1616,
            "D-02": 808
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1298,
            "B-01-S2": 1298
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1260,
            "V-02": 1260,
            "V-03": 1260,
            "V-04": 1260,
            "V-05": 1260,
            "V-06": 1260,
            "V-07": 1260,
            "V-08": 1260,
            "V-09": 1260
          }
        }
      ]
    },
    {
      product: "R902745138",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD82,8",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1700,
            "D-02": 850
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1477,
            "B-01-S2": 1477
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1260,
            "V-02": 1260,
            "V-03": 1260,
            "V-04": 1260,
            "V-05": 1260,
            "V-06": 1260,
            "V-07": 1260,
            "V-08": 1260,
            "V-09": 1260
          }
        }
      ]
    },
    {
      product: "R902745143",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,5",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1245,
            "D-02": 622
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1260,
            "B-01-S2": 1260
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 856,
            "V-02": 856,
            "V-03": 856,
            "V-04": 856,
            "V-05": 856,
            "V-06": 856,
            "V-07": 856,
            "V-08": 856,
            "V-09": 856
          }
        }
      ]
    },
    {
      product: "R902745145",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,5",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1224,
            "D-02": 612
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1381,
            "B-01-S2": 1381
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 856,
            "V-02": 856,
            "V-03": 856,
            "V-04": 856,
            "V-05": 856,
            "V-06": 856,
            "V-07": 856,
            "V-08": 856,
            "V-09": 856
          }
        }
      ]
    },
    {
      product: "R902745147",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD84,0",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1071,
            "D-02": 535
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1428,
            "B-01-S2": 1428
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 856,
            "V-02": 856,
            "V-03": 856,
            "V-04": 856,
            "V-05": 856,
            "V-06": 856,
            "V-07": 856,
            "V-08": 856,
            "V-09": 856
          }
        }
      ]
    },
    {
      product: "R902745149",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD84,0",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1109,
            "D-02": 554
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1530,
            "B-01-S2": 1530
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 856,
            "V-02": 856,
            "V-03": 856,
            "V-04": 856,
            "V-05": 856,
            "V-06": 856,
            "V-07": 856,
            "V-08": 856,
            "V-09": 856
          }
        }
      ]
    },
    {
      product: "R902745161",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,0",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1400,
            "D-02": 700
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1338,
            "B-01-S2": 1338
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1071,
            "V-02": 1071,
            "V-03": 1071,
            "V-04": 1071,
            "V-05": 1071,
            "V-06": 1071,
            "V-07": 1071,
            "V-08": 1071,
            "V-09": 1071
          }
        }
      ]
    },
    {
      product: "R902745163",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,5",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1334,
            "D-02": 667
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1260,
            "B-01-S2": 1260
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1071,
            "V-02": 1071,
            "V-03": 1071,
            "V-04": 1071,
            "V-05": 1071,
            "V-06": 1071,
            "V-07": 1071,
            "V-08": 1071,
            "V-09": 1071
          }
        }
      ]
    },
    {
      product: "R902745165",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,5",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1338,
            "D-02": 669
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1381,
            "B-01-S2": 1381
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1071,
            "V-02": 1071,
            "V-03": 1071,
            "V-04": 1071,
            "V-05": 1071,
            "V-06": 1071,
            "V-07": 1071,
            "V-08": 1071,
            "V-09": 1071
          }
        }
      ]
    },
    {
      product: "R902745167",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,5",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1190,
            "D-02": 595
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1381,
            "B-01-S2": 1381
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 856,
            "V-02": 856,
            "V-03": 856,
            "V-04": 856,
            "V-05": 856,
            "V-06": 856,
            "V-07": 856,
            "V-08": 856,
            "V-09": 856
          }
        }
      ]
    },
    {
      product: "R902745169",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,0",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1452,
            "D-02": 726
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1381,
            "B-01-S2": 1381
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 856,
            "V-02": 856,
            "V-03": 856,
            "V-04": 856,
            "V-05": 856,
            "V-06": 856,
            "V-07": 856,
            "V-08": 856,
            "V-09": 856
          }
        }
      ]
    },
    {
      product: "R902747620",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,0",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1381,
            "D-02": 690
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1338,
            "B-01-S2": 1338
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 856,
            "V-02": 856,
            "V-03": 856,
            "V-04": 856,
            "V-05": 856,
            "V-06": 856,
            "V-07": 856,
            "V-08": 856,
            "V-09": 856
          }
        }
      ]
    },
    {
      product: "R902747621",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,5",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1947,
            "D-02": 973
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1298,
            "B-01-S2": 1298
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1071,
            "V-02": 1071,
            "V-03": 1071,
            "V-04": 1071,
            "V-05": 1071,
            "V-06": 1071,
            "V-07": 1071,
            "V-08": 1071,
            "V-09": 1071
          }
        }
      ]
    },
    {
      product: "R902747824",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD84,0",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 612
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 856,
            "V-02": 856,
            "V-03": 856,
            "V-04": 856,
            "V-05": 856,
            "V-06": 856,
            "V-07": 856,
            "V-08": 856,
            "V-09": 856
          }
        }
      ]
    },
    {
      product: "R902748350",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,2",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 659
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1071,
            "V-02": 1071,
            "V-03": 1071,
            "V-04": 1071,
            "V-05": 1071,
            "V-06": 1071,
            "V-07": 1071,
            "V-08": 1071,
            "V-09": 1071
          }
        }
      ]
    },
    {
      product: "R902970039",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD84,0",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 630
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 856,
            "V-02": 856,
            "V-03": 856,
            "V-04": 856,
            "V-05": 856,
            "V-06": 856,
            "V-07": 856,
            "V-08": 856,
            "V-09": 856
          }
        }
      ]
    },
    {
      product: "R902970233",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,5",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1328,
            "D-02": 664
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1477,
            "B-01-S2": 1477
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1020,
            "V-02": 1020,
            "V-03": 1020,
            "V-04": 1020,
            "V-05": 1020,
            "V-06": 1020,
            "V-07": 1020,
            "V-08": 1020,
            "V-09": 1020
          }
        }
      ]
    },
    {
      product: "R902970275",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,5",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1260,
            "D-02": 630
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1477,
            "B-01-S2": 1477
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 856,
            "V-02": 856,
            "V-03": 856,
            "V-04": 856,
            "V-05": 856,
            "V-06": 856,
            "V-07": 856,
            "V-08": 856,
            "V-09": 856
          }
        }
      ]
    },
    {
      product: "R902970276",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,5",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1224,
            "D-02": 612
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1298,
            "B-01-S2": 1298
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 856,
            "V-02": 856,
            "V-03": 856,
            "V-04": 856,
            "V-05": 856,
            "V-06": 856,
            "V-07": 856,
            "V-08": 856,
            "V-09": 856
          }
        }
      ]
    },
    {
      product: "R902970277",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD84,5",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 1098
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 856,
            "V-02": 856,
            "V-03": 856,
            "V-04": 856,
            "V-05": 856,
            "V-06": 856,
            "V-07": 856,
            "V-08": 856,
            "V-09": 856
          }
        }
      ]
    },
    {
      product: "R902970513",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD82,8",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1477,
            "D-02": 738
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1190,
            "B-01-S2": 1190
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1260,
            "V-02": 1260,
            "V-03": 1260,
            "V-04": 1260,
            "V-05": 1260,
            "V-06": 1260,
            "V-07": 1260,
            "V-08": 1260,
            "V-09": 1260
          }
        }
      ]
    },
    {
      product: "R902970514",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD82,8",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1428,
            "D-02": 714
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1428,
            "B-01-S2": 1428
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1260,
            "V-02": 1260,
            "V-03": 1260,
            "V-04": 1260,
            "V-05": 1260,
            "V-06": 1260,
            "V-07": 1260,
            "V-08": 1260,
            "V-09": 1260
          }
        }
      ]
    },
    {
      product: "R902970515",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD82,8",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1428,
            "D-02": 714
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1338,
            "B-01-S2": 1338
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1260,
            "V-02": 1260,
            "V-03": 1260,
            "V-04": 1260,
            "V-05": 1260,
            "V-06": 1260,
            "V-07": 1260,
            "V-08": 1260,
            "V-09": 1260
          }
        }
      ]
    },
    {
      product: "R902970516",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,0",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1616,
            "D-02": 808
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1224,
            "B-01-S2": 1224
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1260,
            "V-02": 1260,
            "V-03": 1260,
            "V-04": 1260,
            "V-05": 1260,
            "V-06": 1260,
            "V-07": 1260,
            "V-08": 1260,
            "V-09": 1260
          }
        }
      ]
    },
    {
      product: "R902970517",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,0",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1647,
            "D-02": 823
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1224,
            "B-01-S2": 1224
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1260,
            "V-02": 1260,
            "V-03": 1260,
            "V-04": 1260,
            "V-05": 1260,
            "V-06": 1260,
            "V-07": 1260,
            "V-08": 1260,
            "V-09": 1260
          }
        }
      ]
    },
    {
      product: "R902970729",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,2",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 793
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1127,
            "V-02": 1127,
            "V-03": 1127,
            "V-04": 1127,
            "V-05": 1127,
            "V-06": 1127,
            "V-07": 1127,
            "V-08": 1127,
            "V-09": 1127
          }
        }
      ]
    },
    {
      product: "R902970862",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD84,0",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1118,
            "D-02": 559
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1428,
            "B-01-S2": 1428
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 856,
            "V-02": 856,
            "V-03": 856,
            "V-04": 856,
            "V-05": 856,
            "V-06": 856,
            "V-07": 856,
            "V-08": 856,
            "V-09": 856
          }
        }
      ]
    },
    {
      product: "R902970863",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD84,0",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1118,
            "D-02": 559
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1260,
            "B-01-S2": 1260
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 856,
            "V-02": 856,
            "V-03": 856,
            "V-04": 856,
            "V-05": 856,
            "V-06": 856,
            "V-07": 856,
            "V-08": 856,
            "V-09": 856
          }
        }
      ]
    },
    {
      product: "R902970964",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD84,5",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 1071
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 856,
            "V-02": 856,
            "V-03": 856,
            "V-04": 856,
            "V-05": 856,
            "V-06": 856,
            "V-07": 856,
            "V-08": 856,
            "V-09": 856
          }
        }
      ]
    },
    {
      product: "R902972555",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD82,3",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1586,
            "D-02": 793
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1338,
            "B-01-S2": 1338
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1428,
            "V-02": 1428,
            "V-03": 1428,
            "V-04": 1428,
            "V-05": 1428,
            "V-06": 1428,
            "V-07": 1428,
            "V-08": 1428,
            "V-09": 1428
          }
        }
      ]
    },
    {
      product: "R902972556",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD82,3",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1586,
            "D-02": 793
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1338,
            "B-01-S2": 1338
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1428,
            "V-02": 1428,
            "V-03": 1428,
            "V-04": 1428,
            "V-05": 1428,
            "V-06": 1428,
            "V-07": 1428,
            "V-08": 1428,
            "V-09": 1428
          }
        }
      ]
    },
    {
      product: "R902972557",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,0",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1586,
            "D-02": 793
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1338,
            "B-01-S2": 1338
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1428,
            "V-02": 1428,
            "V-03": 1428,
            "V-04": 1428,
            "V-05": 1428,
            "V-06": 1428,
            "V-07": 1428,
            "V-08": 1428,
            "V-09": 1428
          }
        }
      ]
    },
    {
      product: "R902974041",
      family: "piston",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD82,8",
          resourcePriority: [
            "D-01",
            "D-02"
          ],
          unitsPerShift: {
            "D-01": 1586,
            "D-02": 793
          }
        },
        {
          process: "deburring",
          sequence: 2,
          waitWorkdaysBefore: 0,
          setupKey: "--",
          resourcePriority: [
            "B-01-S1",
            "B-01-S2"
          ],
          unitsPerShift: {
            "B-01-S1": 1260,
            "B-01-S2": 1260
          }
        },
        {
          process: "gkm",
          sequence: 3,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1428,
            "V-02": 1428,
            "V-03": 1428,
            "V-04": 1428,
            "V-05": 1428,
            "V-06": 1428,
            "V-07": 1428,
            "V-08": 1428,
            "V-09": 1428
          }
        }
      ]
    },
    {
      product: "R902974042",
      family: "center-pin",
      processes: [
        {
          process: "drilling",
          sequence: 1,
          waitWorkdaysBefore: 0,
          setupKey: "\xD83,5",
          resourcePriority: [
            "D-02"
          ],
          unitsPerShift: {
            "D-02": 1586
          }
        },
        {
          process: "gkm",
          sequence: 2,
          waitWorkdaysBefore: 1,
          setupKey: "GKM",
          resourcePriority: [
            "V-01",
            "V-02",
            "V-03",
            "V-04",
            "V-05",
            "V-06",
            "V-07",
            "V-08",
            "V-09"
          ],
          unitsPerShift: {
            "V-01": 1428,
            "V-02": 1428,
            "V-03": 1428,
            "V-04": 1428,
            "V-05": 1428,
            "V-06": 1428,
            "V-07": 1428,
            "V-08": 1428,
            "V-09": 1428
          }
        }
      ]
    }
  ]
};

// lib/process-master-data.ts
function activeProcessResourceIds(parameter) {
  return parameter.resourcePriority.filter((id) => !parameter.inactiveResourceIds?.includes(id));
}
var FILTER_PROCESS_ORDER = ["turning", "gtm", "diameter-grinding", "form-grinding", "measuring", "milling", "final-inspection", "filter-visual"];
function productionProcessOrder(seed) {
  return seed.productionArea === "cubuk-filtre" ? FILTER_PROCESS_ORDER : PRODUCT_PROCESS_ORDER;
}
function effectiveProductRoute(product, turningResourceId) {
  const route = productProcessRoute(product);
  if (product.family !== "cubuk-filtre") return route;
  if (["L-01", "L-02"].includes(turningResourceId ?? "")) return route.filter((p) => p !== "gtm");
  if (["L-03", "L-04", "L-05", "L-06"].includes(turningResourceId ?? "") && route.includes("turning"))
    return FILTER_PROCESS_ORDER.filter((process2) => process2 === "gtm" || route.includes(process2));
  return route;
}
var PRODUCT_PROCESS_ORDER = ["turning", "drilling", "deburring", "gkm"];
function productProcessRoute(product) {
  return product.route ?? ["turning", ...product.processes.slice().sort((a, b) => a.sequence - b.sequence).map((item) => item.process)];
}
function turningEnabled(master, product) {
  return processMasterDataForProduct(master, product)?.route?.includes("turning") ?? true;
}
var FOUNDATIONAL_PROCESS_MASTER_DATA = process_master_data_default;
function cloneFoundationalProcessMasterData() {
  return JSON.parse(JSON.stringify(FOUNDATIONAL_PROCESS_MASTER_DATA));
}
function processMasterDataForProduct(master, productCode) {
  const code2 = productCode.trim().toUpperCase();
  return master?.products.find((product) => product.product.toUpperCase() === code2);
}
function processProductGroup(product) {
  return product.productGroup?.trim() || product.family;
}
function resourceSupportsProcessProduct(resource, product) {
  if (resource.eligibleProductGroups === void 0) return true;
  const rawGroup = processProductGroup(product);
  if (rawGroup === rawGroup.trim() && resource.eligibleProductGroups[0] === rawGroup) return true;
  const group = rawGroup.toLocaleLowerCase("tr-TR");
  return resource.eligibleProductGroups.some((item) => item.trim().toLocaleLowerCase("tr-TR") === group);
}
function processLabel(process2) {
  return { turning: "Torna", drilling: "Delme", deburring: "\xC7apak alma", gkm: "GKM", gtm: "GTM", "diameter-grinding": "\xC7ap Ta\u015Flama", "form-grinding": "Form Ta\u015Flama", measuring: "\xD6l\xE7me", milling: "Freze", "final-inspection": "Final Kontrol", "filter-visual": "G\xF6z Kontrol" }[process2];
}

// lib/process-waits.ts
function processWaitWorkdays(seed, process2) {
  const item = seed.processWaitSettings?.[process2];
  return item?.enabled ? item.workdays : 0;
}

// lib/shared-charge.ts
function chargeIdNamespace() {
  const value = BigInt(`0x${crypto.randomUUID().replace(/-/g, "")}`);
  return String(BigInt(1e7) + value % BigInt(9e7));
}
function splitByMaxBatchSize(quantity2, maxBatchSize) {
  if (!Number.isSafeInteger(quantity2) || quantity2 <= 0) return [];
  if (!Number.isSafeInteger(maxBatchSize) || maxBatchSize <= 0 || quantity2 <= maxBatchSize) return [quantity2];
  const parts = [];
  let remaining = quantity2;
  while (remaining > 0) {
    const chunk = Math.min(maxBatchSize, remaining);
    parts.push(chunk);
    remaining -= chunk;
  }
  return parts;
}
function equalSplitQuantities(quantity2, count, step = 1e3) {
  if (!Number.isSafeInteger(quantity2) || quantity2 <= 0 || !Number.isSafeInteger(count) || count <= 0) return [];
  if (count === 1) return [quantity2];
  const effectiveStep = [step, 500, 100, 1].find((candidate) => candidate > 0 && quantity2 >= candidate * count) ?? 1;
  const base = Math.floor(quantity2 / count / effectiveStep) * effectiveStep;
  const parts = Array.from({ length: count }, () => base);
  let remainder = quantity2 - base * count;
  for (let index = count - 1; index >= 0 && remainder >= effectiveStep; index -= 1) {
    parts[index] += effectiveStep;
    remainder -= effectiveStep;
  }
  if (remainder > 0) parts[count - 1] += remainder;
  return parts;
}
function allocateSharedQuantity(quantity2, resources, options = {}) {
  if (!Number.isSafeInteger(quantity2) || quantity2 <= 0 || !resources.length) return void 0;
  const limits = resources.filter((item) => Number.isFinite(item.start) && Number.isFinite(item.end) && item.end > item.start);
  if (!limits.length) return void 0;
  const capacity = (item, until) => {
    const clamped = Math.min(until, item.end);
    if (clamped <= item.start + 1e-9) return 0;
    return Math.min(quantity2, Math.max(0, Math.floor(item.capacity(clamped) + 1e-6)));
  };
  const buildResult = (subset, counts) => {
    let total = 0;
    const allocations = [];
    for (let i = 0; i < subset.length; i += 1) {
      const count = counts[i];
      if (!count) continue;
      const timing = subset[i].timing(count);
      if (!Number.isFinite(timing.end) || timing.end > subset[i].end + 1e-6) return void 0;
      total += count;
      allocations.push({ resource: subset[i].resource, quantity: count, ...timing });
    }
    return total === quantity2 ? allocations : void 0;
  };
  const step = options.step ?? 1e3;
  const mode = options.mode ?? "balanced";
  const maxFinishSpreadHours = options.maxFinishSpreadHours ?? 3;
  const allowSubset = options.allowSubset ?? true;
  const minShareRatioOfEqual = options.minShareRatioOfEqual ?? 0.25;
  if (mode === "equal" && limits.length > 1) {
    const equalCounts = equalSplitQuantities(quantity2, limits.length, step);
    if (equalCounts.length === limits.length && equalCounts.every((count, index) => count <= capacity(limits[index], limits[index].end))) {
      const equalResult = buildResult(limits, equalCounts);
      if (equalResult) return equalResult;
    }
  }
  const solveCommonFinish = (subset) => {
    if (!subset.length) return void 0;
    const minStart = Math.min(...subset.map((item) => item.start));
    const maxEnd = Math.max(...subset.map((item) => item.end));
    let low = minStart;
    let high = maxEnd;
    let span = 1;
    let bracketed = false;
    while (minStart + span < maxEnd) {
      const probe = minStart + span;
      if (subset.reduce((sum, item) => sum + capacity(item, probe), 0) >= quantity2) {
        high = probe;
        bracketed = true;
        break;
      }
      low = probe;
      span *= 2;
    }
    if (!bracketed) {
      if (subset.reduce((sum, item) => sum + capacity(item, maxEnd), 0) < quantity2) return void 0;
      high = maxEnd;
    }
    for (let i = 0; i < 48 && high - low > 1e-7; i += 1) {
      const middle = (low + high) / 2;
      if (subset.reduce((sum, item) => sum + capacity(item, middle), 0) >= quantity2) high = middle;
      else low = middle;
    }
    const caps = subset.map((item) => capacity(item, high));
    const sumCaps = caps.reduce((sum, cap) => sum + cap, 0);
    if (sumCaps < quantity2) return void 0;
    let rawCounts;
    if (sumCaps === quantity2) {
      rawCounts = caps;
    } else {
      const exact = caps.map((cap) => cap * quantity2 / sumCaps);
      rawCounts = exact.map((val, i) => Math.min(caps[i], Math.floor(val)));
      let rem = quantity2 - rawCounts.reduce((sum, count) => sum + count, 0);
      const order = subset.map((_, i) => ({ i, frac: exact[i] - rawCounts[i], cap: caps[i] })).filter((entry) => rawCounts[entry.i] < entry.cap).sort((a, b) => b.frac - a.frac || b.cap - a.cap || b.i - a.i);
      for (const entry of order) {
        if (rem <= 0) break;
        rawCounts[entry.i] += 1;
        rem -= 1;
      }
      if (rem > 0) return void 0;
    }
    const activeEnds = [];
    for (let i = 0; i < subset.length; i += 1) {
      if (rawCounts[i] <= 0) continue;
      const timing = subset[i].timing(rawCounts[i]);
      if (!Number.isFinite(timing.end) || timing.end > subset[i].end + 1e-6) return void 0;
      activeEnds.push(timing.end);
    }
    if (!activeEnds.length) return void 0;
    return {
      subset,
      rawCounts,
      maxEnd: Math.max(...activeEnds),
      minEnd: Math.min(...activeEnds)
    };
  };
  const pickLatestStartingIndex = (subset, rawCounts) => {
    const earliestStart = Math.min(...subset.map((item) => item.start));
    let lateIdx = -1;
    for (let i = 0; i < subset.length; i += 1) {
      if (subset[i].start <= earliestStart + 1e-9) continue;
      if (lateIdx === -1) {
        lateIdx = i;
        continue;
      }
      const cur = subset[i];
      const best = subset[lateIdx];
      if (cur.start > best.start + 1e-9 || Math.abs(cur.start - best.start) <= 1e-9 && (rawCounts[i] < rawCounts[lateIdx] || rawCounts[i] === rawCounts[lateIdx] && (cur.setupHours ?? 0) > (best.setupHours ?? 0) || rawCounts[i] === rawCounts[lateIdx] && (cur.setupHours ?? 0) === (best.setupHours ?? 0) && i > lateIdx)) {
        lateIdx = i;
      }
    }
    return lateIdx;
  };
  let current = solveCommonFinish(limits);
  if (!current) return void 0;
  if (allowSubset) {
    const positiveSubset = current.subset.filter((_, i) => current.rawCounts[i] > 0);
    if (positiveSubset.length < current.subset.length) {
      const reduced = solveCommonFinish(positiveSubset);
      if (reduced) current = reduced;
    }
    while (current.subset.length > 1) {
      const lateIdx = pickLatestStartingIndex(current.subset, current.rawCounts);
      if (lateIdx === -1) break;
      const lateItem = current.subset[lateIdx];
      const lateCount = current.rawCounts[lateIdx];
      const reducedSubset = current.subset.filter((_, i) => i !== lateIdx);
      const reduced = solveCommonFinish(reducedSubset);
      if (!reduced) break;
      const equalShare = quantity2 / current.subset.length;
      const isSliver = lateCount < minShareRatioOfEqual * equalShare;
      const makespanGainHours = (reduced.maxEnd - current.maxEnd) * 24;
      const setupThresholdHours = Math.max(1, lateItem.setupHours ?? 0);
      const isSetupDominated = makespanGainHours < setupThresholdHours;
      if (isSliver || isSetupDominated) {
        const pos = reduced.subset.filter((_, i) => reduced.rawCounts[i] > 0);
        current = pos.length < reduced.subset.length ? solveCommonFinish(pos) ?? reduced : reduced;
      } else {
        break;
      }
    }
  }
  const candidateSteps = [...new Set([step, 500, 100, 1].filter((s) => Number.isSafeInteger(s) && s >= 1 && s <= Math.max(1, step)))].sort((a, b) => b - a);
  const cleanSteps = candidateSteps.filter((s) => s > 1);
  const spreadHoursOf = (allocations) => {
    if (allocations.length <= 1) return 0;
    const minEnd = Math.min(...allocations.map((item) => item.end));
    const maxEnd = Math.max(...allocations.map((item) => item.end));
    return (maxEnd - minEnd) * 24;
  };
  const roundSubset = (sol, stepsToTry) => {
    const active = [];
    const activeRaw = [];
    const adjustedRaw = [...sol.rawCounts];
    if (!allowSubset && quantity2 >= sol.subset.length && sol.subset.every((item) => capacity(item, item.end) >= 1)) {
      for (let i = 0; i < adjustedRaw.length; i += 1) {
        if (adjustedRaw[i] > 0) continue;
        let donor = -1;
        for (let j = 0; j < adjustedRaw.length; j += 1) {
          if (adjustedRaw[j] > 1 && (donor === -1 || adjustedRaw[j] > adjustedRaw[donor])) donor = j;
        }
        if (donor === -1) break;
        adjustedRaw[donor] -= 1;
        adjustedRaw[i] = 1;
      }
    }
    for (let i = 0; i < sol.subset.length; i += 1) {
      if (adjustedRaw[i] > 0) {
        active.push(sol.subset[i]);
        activeRaw.push(adjustedRaw[i]);
      }
    }
    if (!active.length) return void 0;
    if (active.length === 1) {
      const single = buildResult(active, [quantity2]);
      return single ? { allocations: single, spreadHours: 0, maxEnd: single[0].end } : void 0;
    }
    let bestFallback;
    const recordCandidate = (counts) => {
      const built = buildResult(active, counts);
      if (!built || built.length !== active.length) return void 0;
      const spreadHours = spreadHoursOf(built);
      const maxEnd = Math.max(...built.map((item) => item.end));
      if (!bestFallback || spreadHours < bestFallback.spreadHours - 1e-6 || Math.abs(spreadHours - bestFallback.spreadHours) <= 1e-6 && maxEnd < bestFallback.maxEnd - 1e-9) {
        bestFallback = { allocations: built, spreadHours, maxEnd };
      }
      if (spreadHours <= maxFinishSpreadHours + 1e-6) {
        return { allocations: built, spreadHours, maxEnd };
      }
      return void 0;
    };
    const balanceExactAcrossBoundaries = (initial) => {
      const counts = [...initial];
      const acceptedInitial = recordCandidate(counts);
      if (acceptedInitial) return acceptedInitial;
      for (let iter = 0; iter < 24; iter += 1) {
        const ends = counts.map((qty, idx) => active[idx].timing(qty).end);
        if (ends.some((end) => !Number.isFinite(end))) break;
        let minIdx = 0;
        let maxIdx = 0;
        for (let i = 1; i < ends.length; i += 1) {
          if (ends[i] < ends[minIdx]) minIdx = i;
          if (ends[i] > ends[maxIdx]) maxIdx = i;
        }
        if (minIdx === maxIdx || counts[maxIdx] <= 1) break;
        const maxTransfer = Math.min(counts[maxIdx] - 1, capacity(active[minIdx], active[minIdx].end) - counts[minIdx]);
        if (maxTransfer < 1) break;
        let lo = 1;
        let hi = maxTransfer;
        while (lo < hi) {
          const mid = Math.floor((lo + hi) / 2);
          const minEnd = active[minIdx].timing(counts[minIdx] + mid).end;
          const maxEnd = active[maxIdx].timing(counts[maxIdx] - mid).end;
          if (!Number.isFinite(minEnd) || minEnd > active[minIdx].end + 1e-6 || minEnd >= maxEnd) {
            hi = mid;
          } else {
            lo = mid + 1;
          }
        }
        const probes = [...new Set([1, lo - 1, lo, lo + 1].filter((d) => d >= 1 && d <= maxTransfer))];
        let bestDelta = -1;
        let bestSpread = (ends[maxIdx] - ends[minIdx]) * 24;
        let bestMaxEnd = ends[maxIdx];
        for (const delta of probes) {
          const trial = [...counts];
          trial[minIdx] += delta;
          trial[maxIdx] -= delta;
          const accepted = recordCandidate(trial);
          if (accepted) return accepted;
          const built = buildResult(active, trial);
          if (!built || built.length !== active.length) continue;
          const spread = spreadHoursOf(built);
          const mEnd = Math.max(...built.map((item) => item.end));
          if (spread < bestSpread - 1e-6 || Math.abs(spread - bestSpread) <= 1e-6 && mEnd < bestMaxEnd - 1e-9) {
            bestDelta = delta;
            bestSpread = spread;
            bestMaxEnd = mEnd;
          }
        }
        if (bestDelta === -1) break;
        counts[minIdx] += bestDelta;
        counts[maxIdx] -= bestDelta;
      }
      return void 0;
    };
    for (const candidateStep of stepsToTry) {
      if (candidateStep === 1) {
        const accepted = balanceExactAcrossBoundaries(activeRaw);
        if (accepted) return accepted;
        continue;
      }
      if (quantity2 < candidateStep * active.length) continue;
      const rounded = activeRaw.map((count) => Math.floor(count / candidateStep) * candidateStep);
      let remainder = quantity2 - rounded.reduce((sum, val) => sum + val, 0);
      let seedPossible = true;
      for (let i = 0; i < active.length; i += 1) {
        if (rounded[i] > 0) continue;
        if (remainder < candidateStep) {
          seedPossible = false;
          break;
        }
        const t = active[i].timing(candidateStep);
        if (!Number.isFinite(t.end) || t.end > active[i].end + 1e-6) {
          seedPossible = false;
          break;
        }
        rounded[i] = candidateStep;
        remainder -= candidateStep;
      }
      if (!seedPossible) continue;
      const timings = [];
      let baseValid = true;
      for (let i = 0; i < active.length; i += 1) {
        const t = active[i].timing(rounded[i]);
        if (!Number.isFinite(t.end) || t.end > active[i].end + 1e-6) {
          baseValid = false;
          break;
        }
        timings.push(t);
      }
      if (!baseValid) continue;
      const assignChunk = (chunk) => {
        let bestIdx = -1;
        let bestSpread = Number.POSITIVE_INFINITY;
        let bestMaxEnd = Number.POSITIVE_INFINITY;
        let bestTiming;
        for (let i = 0; i < active.length; i += 1) {
          const nextQty = rounded[i] + chunk;
          const candTiming = active[i].timing(nextQty);
          if (!Number.isFinite(candTiming.end) || candTiming.end > active[i].end + 1e-6) continue;
          let minEnd = candTiming.end;
          let maxEnd = candTiming.end;
          for (let j = 0; j < active.length; j += 1) {
            if (j === i) continue;
            const end = timings[j].end;
            if (end < minEnd) minEnd = end;
            if (end > maxEnd) maxEnd = end;
          }
          const spread = maxEnd - minEnd;
          const better = bestIdx === -1 || spread < bestSpread - 1e-9 || Math.abs(spread - bestSpread) <= 1e-9 && maxEnd < bestMaxEnd - 1e-9 || Math.abs(spread - bestSpread) <= 1e-9 && Math.abs(maxEnd - bestMaxEnd) <= 1e-9 && i > bestIdx;
          if (better) {
            bestIdx = i;
            bestSpread = spread;
            bestMaxEnd = maxEnd;
            bestTiming = candTiming;
          }
        }
        if (bestIdx === -1 || !bestTiming) return false;
        rounded[bestIdx] += chunk;
        timings[bestIdx] = bestTiming;
        return true;
      };
      let feasible = true;
      while (remainder >= candidateStep) {
        if (!assignChunk(candidateStep)) {
          feasible = false;
          break;
        }
        remainder -= candidateStep;
      }
      if (feasible && remainder > 0) {
        if (!assignChunk(remainder)) {
          feasible = false;
        } else {
          remainder = 0;
        }
      }
      if (feasible && remainder === 0) {
        const accepted = recordCandidate(rounded);
        if (accepted) return accepted;
      }
    }
    return bestFallback;
  };
  const tryWithLatePruning = (stepsToTry) => {
    let best = roundSubset(current, stepsToTry);
    if (best && best.spreadHours <= maxFinishSpreadHours + 1e-6) return best;
    if (!allowSubset) return best;
    let probe = current;
    while (probe.subset.length > 1) {
      const lateIdx = pickLatestStartingIndex(probe.subset, probe.rawCounts);
      if (lateIdx === -1) break;
      const reducedSubset = probe.subset.filter((_, i) => i !== lateIdx);
      const reduced = solveCommonFinish(reducedSubset);
      if (!reduced) break;
      const pos = reduced.subset.filter((_, i) => reduced.rawCounts[i] > 0);
      probe = pos.length < reduced.subset.length ? solveCommonFinish(pos) ?? reduced : reduced;
      const candidate = roundSubset(probe, stepsToTry);
      if (candidate) {
        if (candidate.spreadHours <= maxFinishSpreadHours + 1e-6) return candidate;
        if (!best || candidate.spreadHours < best.spreadHours - 1e-6) best = candidate;
      }
    }
    return best;
  };
  let bestClean;
  if (cleanSteps.length > 0) {
    bestClean = tryWithLatePruning(cleanSteps);
    if (bestClean && bestClean.spreadHours <= maxFinishSpreadHours + 1e-6) {
      return bestClean.allocations;
    }
  }
  const bestExact = tryWithLatePruning([1]);
  if (bestExact && bestExact.spreadHours <= maxFinishSpreadHours + 1e-6) {
    return bestExact.allocations;
  }
  if (bestExact && (!bestClean || bestExact.spreadHours < bestClean.spreadHours - 1e-6)) {
    return bestExact.allocations;
  }
  if (bestClean) return bestClean.allocations;
  return buildResult(current.subset, current.rawCounts);
}
var DEFAULT_FILTER_SINGLE_MACHINE_THRESHOLD = 1e5;
var FILTER_SINGLE_MACHINE_PROCESSES = /* @__PURE__ */ new Set([
  "turning",
  "gtm",
  "diameter-grinding",
  "form-grinding",
  "measuring"
]);
function normalizeFilterSingleMachineThreshold(value) {
  if (typeof value === "number" && Number.isSafeInteger(value) && value >= 0) {
    return value;
  }
  return DEFAULT_FILTER_SINGLE_MACHINE_THRESHOLD;
}
function filterSingleMachineThreshold(seed) {
  if (seed.productionArea !== "cubuk-filtre") return 0;
  return normalizeFilterSingleMachineThreshold(seed.filterSingleMachineThreshold);
}
function filterProductOrderQuantity(seed, product) {
  const key = product.trim().toUpperCase();
  if (!key) return 0;
  let total = 0;
  for (const order of seed.orders ?? []) {
    if (order.product.trim().toUpperCase() === key) {
      total += Math.max(0, Number(order.quantity) || 0);
    }
  }
  return total;
}
function requiresFilterSingleMachine(seed, product, process2) {
  if (seed.productionArea !== "cubuk-filtre") return false;
  if (!FILTER_SINGLE_MACHINE_PROCESSES.has(process2)) return false;
  const threshold = filterSingleMachineThreshold(seed);
  if (threshold <= 0) return false;
  return filterProductOrderQuantity(seed, product) < threshold;
}

// lib/production-interruptions.ts
function activeLotInterruptions(seed, lot) {
  return (seed.productionInterruptions ?? []).filter((item) => isProductionInterruption(item) && !item.completedAt && lot?.interruptionIds?.includes(item.id));
}
function isProductionInterruption(item) {
  return !item.cpmReversalAt && item.producedQuantity !== 0 && item.kind !== "partial-completion";
}
function isProtectedProductionRemainder(item) {
  return item.producedQuantity !== 0;
}
function hasActiveProductionInterruption(seed, chargeId, interruptionId) {
  const records = seed.productionInterruptions ?? [];
  if (records.some((item) => isProductionInterruption(item) && !item.completedAt && (Boolean(chargeId && item.chargeId === chargeId) || item.id === interruptionId))) return true;
  return Boolean(interruptionId && !records.some((item) => item.id === interruptionId));
}
function hasProtectedProductionRemainder(seed, chargeId, interruptionId) {
  const records = seed.productionInterruptions ?? [];
  if (records.some((item) => isProtectedProductionRemainder(item) && (Boolean(chargeId && item.chargeId === chargeId) || item.id === interruptionId))) return true;
  return Boolean(interruptionId && !records.some((item) => item.id === interruptionId));
}
function hasRecordedTurningProduction(seed, batch) {
  if (batch.sharedCharge && (seed.machines.some((machine) => machine.currentJob.quantity > 0 && machine.currentJob.sharedCharge?.id === batch.sharedCharge.id) || (seed.wipLots ?? []).some((lot) => lot.sharedCharge?.id === batch.sharedCharge.id) || (seed.productionHistory ?? []).some((entry) => entry.inventoryStatus !== "voided" && entry.completedQuantity > 0 && entry.sharedCharge?.id === batch.sharedCharge.id))) return true;
  const key = (value) => (value ?? "").trim().toUpperCase();
  const sameWork = (record) => Boolean(key(batch.workOrder)) && key(record.workOrder) === key(batch.workOrder) && key(record.product) === key(batch.product);
  const events = (seed.productionInterruptions ?? []).filter((item) => item.chargeId === batch.id || item.id === batch.interruptionId || !item.chargeId && sameWork(item));
  const eventIds = new Set(events.map((item) => item.id));
  const linkedEvent = (ids) => ids?.some((id) => eventIds.has(id)) ?? false;
  if (events.some((item) => item.producedQuantity !== 0)) return true;
  if (batch.interruptionId && !events.some((item) => item.id === batch.interruptionId)) return true;
  if (events.some((item) => item.id === batch.interruptionId && item.chargeId !== batch.id)) return true;
  if (seed.machines.some((machine) => machine.currentJob.quantity > 0 && (machine.currentJob.batchId === batch.id || !machine.currentJob.batchId && sameWork(machine.currentJob)))) return true;
  if ((seed.productionHistory ?? []).some((item) => item.inventoryStatus !== "voided" && item.completedQuantity !== 0 && (item.sourceBatchId === batch.id || (!item.sourceBatchId || item.sourceBatchId === item.id) && sameWork(item) || linkedEvent(item.interruptionIds)))) return true;
  if ((seed.wipLots ?? []).some((item) => item.sourceBatchId === batch.id || (!item.sourceBatchId || item.sourceBatchId === item.sourceHistoryEntryId) && sameWork(item) || linkedEvent(item.interruptionIds))) return true;
  return (seed.processCurrentJobs ?? []).some((item) => item.batchId === batch.id || !item.batchId && sameWork(item));
}

// lib/factory-time.ts
var FACTORY_TIME_ZONE = "Europe/Istanbul";
var ISTANBUL_FIXED_UTC_PLUS_3_MS = Date.UTC(2017, 0, 1);
var ISTANBUL_OFFSET_MS = 3 * 36e5;
var EXCEL_EPOCH_UTC_MS = Date.UTC(1899, 11, 30);
var factoryDateFormatter = new Intl.DateTimeFormat("en-US", {
  timeZone: FACTORY_TIME_ZONE,
  year: "numeric",
  month: "2-digit",
  day: "2-digit"
});
var factoryDateTimeFormatter = new Intl.DateTimeFormat("en-US", {
  timeZone: FACTORY_TIME_ZONE,
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23"
});
function factoryNowSerial(value = /* @__PURE__ */ new Date()) {
  const date = value instanceof Date ? value : new Date(value);
  const ms = date.getTime();
  if (ms >= ISTANBUL_FIXED_UTC_PLUS_3_MS) {
    const shiftedMinutes = Math.floor((ms + ISTANBUL_OFFSET_MS) / 6e4);
    return (shiftedMinutes * 6e4 - EXCEL_EPOCH_UTC_MS) / 864e5;
  }
  return (Date.parse(`${factoryDateTimeInput(date)}:00Z`) - EXCEL_EPOCH_UTC_MS) / 864e5;
}
function factoryDateParts(value) {
  const ms = value.getTime();
  if (ms >= ISTANBUL_FIXED_UTC_PLUS_3_MS) {
    const shifted = new Date(ms + ISTANBUL_OFFSET_MS);
    return {
      year: shifted.getUTCFullYear(),
      month: shifted.getUTCMonth() + 1,
      day: shifted.getUTCDate()
    };
  }
  const parts = factoryDateFormatter.formatToParts(value);
  const part = (type) => Number(parts.find((item) => item.type === type)?.value ?? 0);
  return { year: part("year"), month: part("month"), day: part("day") };
}
function factoryDateInput(value = /* @__PURE__ */ new Date()) {
  const date = value instanceof Date ? value : new Date(value);
  const { year, month, day } = factoryDateParts(date);
  return `${String(year).padStart(4, "0")}-${String(month).padStart(2, "0")}-${String(day).padStart(2, "0")}`;
}
function factoryDateTimeInput(value = /* @__PURE__ */ new Date()) {
  const date = value instanceof Date ? value : new Date(value);
  const ms = date.getTime();
  if (ms >= ISTANBUL_FIXED_UTC_PLUS_3_MS) {
    const shifted = new Date(ms + ISTANBUL_OFFSET_MS);
    return `${String(shifted.getUTCFullYear()).padStart(4, "0")}-${String(shifted.getUTCMonth() + 1).padStart(2, "0")}-${String(shifted.getUTCDate()).padStart(2, "0")}T${String(shifted.getUTCHours()).padStart(2, "0")}:${String(shifted.getUTCMinutes()).padStart(2, "0")}`;
  }
  const parts = factoryDateTimeFormatter.formatToParts(date);
  const part = (type) => parts.find((item) => item.type === type)?.value ?? "00";
  return `${part("year")}-${part("month")}-${part("day")}T${part("hour")}:${part("minute")}`;
}

// lib/production-archive.ts
function processDifferences(seed, lots, order, at) {
  const onHold = lots.filter((l) => l.stage === "on-hold");
  if (!onHold.length || onHold.some((l) => !l.cpmBalanceReview) || order.orderStatus === 99) return [];
  const totalHeld = onHold.reduce((sum, l) => sum + l.availableQuantity, 0);
  const firstSourceId = onHold[0].sourceHistoryEntryId;
  const heldProcesses = onHold.map((l) => l.heldNextProcess);
  if (totalHeld <= 0 || totalHeld >= 200 || !firstSourceId || heldProcesses.some((p) => !p || !cpmProcessCode(p)) || new Set(heldProcesses).size !== onHold.length || lots.some((l) => l.sharedCharge || l.manualReceipt || l.cpmProvenance?.source === "manual" || l.sourceHistoryEntryId !== firstSourceId || activeLotInterruptions(seed, l).length) || seed.machines.some((m) => m.currentJob.quantity > 0 && m.currentJob.workOrder?.trim() === onHold[0].workOrder.trim()) || seed.manualBatches?.some((b) => b.workOrder?.trim() === onHold[0].workOrder.trim() && (b.locked || b.routeCommitted || b.status === "planned"))) return [];
  const closed = [];
  for (const held of onHold) {
    const process2 = held.heldNextProcess;
    if (!Number.isSafeInteger(held.availableQuantity) || held.availableQuantity <= 0 || !Number.isFinite(held.readyAt) || held.readyAt > at || seed.processCurrentJobs?.some((j) => j.wipLotId === held.id) || lots.some((l) => seed.processOperationOverrides?.some((o) => o.batchId === l.id && (l === held || o.process === process2 || Boolean(o.parallelAllocations?.length))))) continue;
    const [stage, duplicate] = order.stages?.filter((s) => s.workCenterCode === cpmProcessCode(process2)) ?? [];
    const good = stage?.goodQty;
    const scrap = stage?.scrapQty;
    const input = held.completedSteps.at(-1)?.quantity;
    const run = stage?.lastRunAt;
    if (duplicate || !good || !input || scrap == null || scrap < 0 || !run || !Number.isFinite(Date.parse(run)) || factoryNowSerial(run) > at || ![input, good, scrap].every(Number.isSafeInteger) || stage.totalProducedQty != null && stage.totalProducedQty !== good + scrap || input !== good + scrap + held.availableQuantity) continue;
    const threshold = process2 === "gkm" ? CPM_GKM_AUTO_COMPLETE_MIN_RATIO : CPM_DOWNSTREAM_AUTO_COMPLETE_MIN_RATIO;
    if ((good + scrap) * 100 < input * Math.round(threshold * 100)) continue;
    const children = seed.wipLots?.filter((l) => l.parentLotId === held.id) ?? [];
    if (children.length !== 1 || children[0].workOrder !== held.workOrder || children[0].product !== held.product || !children[0].completedSteps.some((s) => s.process === process2 && s.quantity === good)) continue;
    closed.push([held.id, { process: process2, threshold, shipped: 0, good, ready: 0, held: held.availableQuantity }]);
  }
  return closed;
}
function closedShipmentDifferences(seed, snapshot) {
  const closed = /* @__PURE__ */ new Map();
  if ((seed.productionArea ?? "torna") !== "torna" || snapshot?.area !== "torna" || !Number.isFinite(Date.parse(snapshot.capturedAt))) return closed;
  const at = factoryNowSerial(snapshot.capturedAt);
  const conflicts = conflictingReceiptKeys(snapshot.workOrders);
  const orders = new Map(snapshot.workOrders.map((o) => [receiptKey(o.uretimNo, o.product), o]));
  const groups = /* @__PURE__ */ new Map();
  for (const lot of seed.wipLots ?? []) {
    if (!lot.workOrder?.trim() || lot.availableQuantity === 0 || ["delivered", "scrapped"].includes(lot.stage)) continue;
    const key = receiptKey(lot.workOrder, lot.product);
    const group = groups.get(key) ?? [];
    group.push(lot);
    groups.set(key, group);
  }
  for (const [key, lots] of groups) {
    const order = orders.get(key);
    if (!order || conflicts.has(key)) continue;
    for (const [id, diff] of processDifferences(seed, lots, order, at)) closed.set(id, diff);
    const stages = order.stages?.filter((s) => s.workCenterCode === "290");
    const good = stages?.length === 1 ? stages[0].goodQty : void 0;
    if (!good || !Number.isSafeInteger(good) || good <= 0) continue;
    const proof = warehouse145hEvidence(order, snapshot.capturedAt);
    if (proof.status !== "confirmed" || !proof.quantity) continue;
    const shares = proof.lines.map((doc) => packageShare(seed, doc));
    if (shares.some((q) => q == null)) continue;
    const shipped = shares.reduce((sum, q) => sum + q, 0);
    if (!shipped || shipped > good || shipped * 100 < good * 95) continue;
    const wo = order.uretimNo.trim();
    if (seed.machines.some((m) => m.currentJob.quantity > 0 && m.currentJob.workOrder?.trim() === wo) || seed.manualBatches?.some((b) => b.workOrder?.trim() === wo && (b.status === "planned" || b.locked || b.routeCommitted))) continue;
    if (lots.some((lot) => !Number.isSafeInteger(lot.availableQuantity) || lot.availableQuantity <= 0 || lot.sharedCharge || !Number.isFinite(lot.readyAt) || lot.readyAt > at || activeLotInterruptions(seed, lot).length || seed.processCurrentJobs?.some((j) => j.wipLotId === lot.id) || seed.processOperationOverrides?.some((o) => o.batchId === lot.id) || !(lot.stage === "delivery-ready" || lot.stage === "on-hold" && lot.cpmBalanceReview))) continue;
    if (lots.length > 1 && (!lots[0].sourceHistoryEntryId || lots.some((l) => l.sourceHistoryEntryId !== lots[0].sourceHistoryEntryId) || new Set(lots.map((l) => l.stage)).size !== lots.length)) continue;
    const ready = lots.find((l) => l.stage === "delivery-ready")?.availableQuantity ?? 0;
    const held = lots.find((l) => l.stage === "on-hold")?.availableQuantity ?? 0;
    if (ready + held >= 200) continue;
    const difference = { shipped, good, ready, held };
    for (const lot of lots) closed.set(lot.id, difference);
  }
  return closed;
}

// lib/filter-quality-calendar.ts
var FILTER_QUALITY_RESOURCE = "CF-KALITE";
function filterQualityReadyAt(seed, completed) {
  if (!Number.isFinite(completed) || completed <= 0) throw new Error("Kalite bekleme ba\u015Flang\u0131c\u0131 ge\xE7ersiz.");
  const fraction = completed - Math.floor(completed);
  const resource = { id: FILTER_QUALITY_RESOURCE, shiftFactor: seed.filterQualityShifts ?? 1 };
  for (let day = Math.floor(completed) + 1; day <= Math.floor(completed) + 3660; day++) {
    if (machineDayCapacity(seed, resource, day).shifts > 0) return day + fraction;
  }
  throw new Error("Kalite bekleme takviminde a\xE7\u0131k \xE7al\u0131\u015Fma g\xFCn\xFC bulunamad\u0131.");
}

// lib/flow-settings.ts
function validateFlowSettings(value) {
  const fail2 = () => {
    throw new Error("Ak\u0131\u015F ayarlar\u0131 ge\xE7ersiz. S\xFCreler 0\u201310080 dakika, vardiyalar 0\u20133 olmal\u0131; ayn\u0131 ge\xE7i\u015F i\xE7in yaln\u0131zca bir etkin kural kullan\u0131labilir.");
  };
  if (!value || typeof value !== "object") return fail2();
  const v = value;
  const shifts = (n) => Number.isInteger(n) && n >= 0 && n <= 3;
  const minutes = (n) => typeof n === "number" && Number.isFinite(n) && n >= 0 && n <= 10080;
  if (v.version !== 1 || v.department !== "piston" || typeof v.enabled !== "boolean" || !shifts(v.defaultShifts) || !Array.isArray(v.rules) || v.rules.length > 100 || !Array.isArray(v.shiftOverrides) || v.shiftOverrides.length > 3660) return fail2();
  const dates = /* @__PURE__ */ new Set();
  for (const item of v.shiftOverrides) {
    if (!item || !Number.isInteger(item.date) || item.date <= 0 || item.date > 2958465 || !shifts(item.shifts) || dates.has(item.date)) return fail2();
    dates.add(item.date);
  }
  const ids = /* @__PURE__ */ new Set(), transitions = /* @__PURE__ */ new Set();
  const order = ["turning", "drilling", "deburring", "gkm", "delivery"];
  for (const rule of v.rules) {
    if (!rule || typeof rule.id !== "string" || !rule.id.trim() || ids.has(rule.id) || !["piston", "center-pin"].includes(rule.family) || !["dynamic", "static"].includes(rule.mode) || typeof rule.active !== "boolean" || typeof rule.description !== "string" || rule.description.length > 500 || !minutes(rule.minutes) || order.indexOf(rule.from) < 0 || order.indexOf(rule.from) >= 4 || order.indexOf(rule.to) <= order.indexOf(rule.from) || rule.to === "delivery" && rule.mode !== "static") return fail2();
    ids.add(rule.id);
    const key = `${rule.family}:${rule.from}:${rule.to}`;
    if (rule.active && transitions.has(key)) return fail2();
    if (rule.active) transitions.add(key);
  }
  for (const process2 of ["drilling", "deburring", "gkm"]) {
    const setup = v.setupMinutes?.[process2];
    if (!setup || !["first", "sameProduct", "sameKey", "differentKey", "differentFamily"].every((key) => minutes(setup[key]))) return fail2();
  }
  return structuredClone(v);
}
function flowRule(seed, family, from, to) {
  return seed.productionArea !== "cubuk-filtre" && seed.flowSettings?.enabled ? seed.flowSettings.rules.find((rule) => rule.active && rule.family === family && rule.from === from && rule.to === to) : void 0;
}
function addDepartmentWorkMinutes(seed, start, minutes) {
  if (!minutes) return start;
  const settings = seed.flowSettings;
  const shiftHours = Math.max(1, Math.min(24, seed.setupSettings?.shiftHours ?? 8));
  let cursor = start, remaining = minutes;
  for (let guard = 0; guard < 36600; guard += 1) {
    const day = Math.floor(cursor);
    const sunday = new Date(Date.UTC(1899, 11, 30) + day * 864e5).getUTCDay() === 0;
    const holiday = seed.holidays.find((item) => Math.floor(item.serial) === day);
    const override = settings.shiftOverrides.find((item) => item.date === day);
    const shifts = override?.shifts ?? (holiday ? holiday.workingShifts ?? 0 : sunday ? 0 : settings.defaultShifts);
    const end = day + Math.min(24, shifts * shiftHours) / 24;
    const available = Math.max(0, end - cursor) * 1440;
    if (available + 1e-7 >= remaining) return cursor + remaining / 1440;
    remaining -= available;
    cursor = day + 1;
  }
  throw new Error("Piston b\xF6l\xFCm\xFC i\xE7in \xE7al\u0131\u015F\u0131labilir bekleme saati bulunamad\u0131. Vardiya ve Mesai Bilgileri\u2019ni kontrol edin.");
}

// lib/delivery-calendar.ts
var EXCEL_EPOCH = Date.UTC(1899, 11, 30);
var DAY_MS = 864e5;
var TURNING_DELIVERY_LEAD_WORKDAYS = 4;
function dayOfWeek(serial2) {
  return new Date(EXCEL_EPOCH + Math.floor(serial2) * DAY_MS).getUTCDay();
}
function addDeliveryWorkdays(completionSerial, workdays) {
  if (!Number.isFinite(completionSerial) || completionSerial <= 0) return completionSerial;
  const fraction = completionSerial - Math.floor(completionSerial);
  let serial2 = Math.floor(completionSerial);
  let remaining = Math.max(0, Math.trunc(workdays));
  while (remaining > 0) {
    serial2 += 1;
    if (dayOfWeek(serial2) !== 0) remaining -= 1;
  }
  return serial2 + fraction;
}
function isFactoryWorkday(seed, serialValue) {
  const serial2 = Math.floor(serialValue);
  const addedShift = (seed.calendarEvents ?? []).some(
    (event) => event.kind === "shift" && event.shiftCount > 0 && serial2 >= Math.floor(event.start) && serial2 <= Math.floor(event.end)
  );
  if (addedShift) return true;
  const holiday = seed.holidays.find((item) => Math.floor(item.serial) === serial2);
  if (holiday) return (holiday.workingShifts ?? 0) > 0;
  return dayOfWeek(serial2) !== 0;
}
function addFactoryWorkdays(seed, startValue, workdaysValue) {
  if (!Number.isFinite(startValue) || startValue <= 0) return startValue;
  const workdays = Math.max(0, Math.trunc(workdaysValue));
  if (!workdays) return startValue;
  let serial2 = Math.floor(startValue);
  let remaining = workdays;
  while (remaining > 0) {
    serial2 += 1;
    if (isFactoryWorkday(seed, serial2)) remaining -= 1;
  }
  return serial2;
}
function turningDeliveryReadyAt(completionSerial) {
  return addDeliveryWorkdays(completionSerial, TURNING_DELIVERY_LEAD_WORKDAYS);
}
function routedDeliveryReadyAt(seed, routeCompletionSerial, family, lastProcess = "gkm") {
  const rule = family ? flowRule(seed, family, lastProcess, "delivery") : void 0;
  if (rule?.mode === "static") return addDepartmentWorkMinutes(seed, routeCompletionSerial, rule.minutes);
  return seed.productionArea === "cubuk-filtre" ? seed.monthlyCustomerDemand ? filterQualityReadyAt(seed, routeCompletionSerial) : routeCompletionSerial + 0.5 : addFactoryWorkdays(seed, routeCompletionSerial, processWaitWorkdays(seed, lastProcess));
}

// lib/delivery-readiness.ts
function datedEvents(seed, result, processPlan, snapshot, filterById) {
  const representedBatchIds = /* @__PURE__ */ new Set([
    ...processPlan.jobs.filter((job) => job.source === "turning-plan" && Boolean(seed.processMasterData)).map((job) => job.batchId),
    ...(seed.wipLots ?? []).map((lot) => lot.sourceBatchId).filter(Boolean)
  ]);
  const representedLotIds = new Set(processPlan.jobs.filter((job) => job.source === "wip" && job.deliveryReadyAt > 0).map((job) => job.batchId));
  const filterQuantities = seed.productionArea === "cubuk-filtre" ? filterById ?? new Map(filterCommittedSupply(seed, result.batches).map((row) => [row.id, row.quantity])) : void 0;
  const routed = processPlan.jobs.filter((job) => {
    const lot = seed.wipLots?.find((item) => item.id === job.wipLotId);
    return !lot || lot.stage !== "on-hold" && lot.stage !== "unclassified";
  }).filter((job) => job.quantity > 0 && job.deliveryReadyAt > 0 && (Boolean(processMasterDataForProduct(seed.processMasterData, job.product)?.route) || job.operations.some((operation) => operation.process === "gkm") || (seed.wipLots ?? []).some((lot) => lot.id === job.wipLotId && lot.stage === "delivery-ready"))).map((job) => ({ id: `route:${job.batchId}`, product: job.product.toUpperCase(), quantity: filterQuantities?.get(job.source === "wip" ? `wip:${job.wipLotId}` : job.source === "current-turning" ? `current:${job.turningMachineId}` : `batch:${job.batchId}`) ?? filterSupplyGoodPieces(seed, job.product, job.quantity, Boolean(seed.wipLots?.find((lot) => lot.id === job.wipLotId && lot.stage === "delivery-ready"))), readyAt: job.deliveryReadyAt, source: "routed", routeSource: job.source, wipLotId: job.wipLotId }));
  const fallbackBatches = result.batches.filter((batch) => !seed.processMasterData && batch.status === "planned" && !hasActiveProductionInterruption(seed, batch.id, batch.interruptionId) && batch.quantity > 0 && batch.end > 0 && !representedBatchIds.has(batch.id)).map((batch) => ({ id: `batch:${batch.id}`, product: batch.product.toUpperCase(), quantity: filterTurningGoodPieces(seed, batch.product, batch.quantity), readyAt: turningDeliveryReadyAt(batch.end), source: "turning-fallback" }));
  const fallbackReadyWip = (seed.wipLots ?? []).filter((lot) => !seed.processMasterData && lot.stage === "delivery-ready" && lot.availableQuantity > 0 && lot.readyAt > 0 && !representedLotIds.has(lot.id)).map((lot) => ({ id: `wip:${lot.id}`, product: lot.product.toUpperCase(), quantity: lot.availableQuantity, readyAt: lot.readyAt, source: "wip-fallback", wipLotId: lot.id }));
  const { byLot } = shipmentStock(seed, snapshot);
  return [...routed, ...fallbackBatches, ...fallbackReadyWip].map((event) => event.wipLotId && byLot.has(event.wipLotId) && !(event.source === "routed" && filterQuantities?.has(`wip:${event.wipLotId}`)) ? { ...event, quantity: Math.max(0, event.quantity - byLot.get(event.wipLotId)) } : event).filter((event) => event.quantity > 0 && Number.isFinite(event.readyAt) && event.readyAt > 0).sort((left, right) => left.readyAt - right.readyAt || left.id.localeCompare(right.id));
}
function buildDeliveryReadinessEvents(seed, result, plan = buildDownstreamProcessPlan(seed, result), snapshot, filterById) {
  return datedEvents(seed, result, plan, snapshot, filterById);
}
function pendingTurningStarts(seed, result, snapshot) {
  const pending = /* @__PURE__ */ new Map();
  if (seed.productionArea === "cubuk-filtre" || snapshot?.area !== "torna" || !Number.isFinite(Date.parse(snapshot.capturedAt))) return pending;
  const observedAt = factoryNowSerial(snapshot.capturedAt);
  const key = (workOrder, product) => JSON.stringify([workOrder.trim(), product.trim().toUpperCase()]);
  const orders = /* @__PURE__ */ new Map();
  for (const order of snapshot.workOrders) {
    const id = key(order.uretimNo, order.product);
    orders.set(id, orders.has(id) ? null : order);
  }
  for (const batch of result.batches) {
    if (batch.status !== "planned" || !batch.workOrder?.trim() || batch.interruptionId || !(batch.start > 0 && batch.start < observedAt)) continue;
    const order = orders.get(key(batch.workOrder, batch.product));
    if (order?.currentStage === "not-started" && order.turningProducedQty === 0 && !order.turningLastRunAt && !order.turningGoodQty && !order.turningTotalProducedQty && !order.turningScrapQty) {
      pending.set(batch.id, batch.machineId);
    }
  }
  return pending;
}
function buildDeliveryReadinessProjection(seed, result, snapshot, planned = result) {
  const plan = buildDownstreamProcessPlan(seed, result);
  const closed = closedShipmentDifferences(seed, snapshot);
  const pending = pendingTurningStarts(seed, planned, snapshot);
  const events = datedEvents(seed, result, plan, snapshot).filter((event) => {
    if (event.wipLotId && closed.has(event.wipLotId)) return false;
    if (event.routeSource !== "turning-plan" && event.source !== "turning-fallback") return true;
    return !pending.has(event.id.slice(event.id.indexOf(":") + 1));
  });
  const { byLot, byEntry } = shipmentStock(seed, snapshot);
  const subjects = /* @__PURE__ */ new Map();
  const put = (subject) => {
    if (!Number.isSafeInteger(subject.quantity) || subject.quantity < 0) throw new Error(`${subject.product} i\xE7in teslimat miktar\u0131 ge\xE7ersiz.`);
    const remaining = subject.quantity - (subject.source === "wip" ? byLot.get(subject.id) ?? 0 : 0);
    if (remaining > 0) subjects.set(subject.id, { ...subject, quantity: remaining });
  };
  const scheduledOpeningByKey = /* @__PURE__ */ new Map();
  for (const job of plan.jobs) {
    if (job.wipLotId && closed.has(job.wipLotId)) continue;
    put({ id: job.batchId, product: job.product, quantity: job.quantity, workOrder: job.workOrder, source: job.source });
    if (job.stockOpeningGroupId) {
      const key = `${job.stockOpeningGroupId}:${job.product.trim().toUpperCase()}`;
      scheduledOpeningByKey.set(key, (scheduledOpeningByKey.get(key) ?? 0) + job.quantity);
    }
  }
  for (const row of seed.processStockSettings?.opening ?? []) {
    if (row.quantity <= 0) continue;
    const key = `${row.groupId}:${row.product.trim().toUpperCase()}`;
    const remainder = Math.max(0, row.quantity - (scheduledOpeningByKey.get(key) ?? 0));
    if (remainder > 0) put({ id: `stock-count:${row.groupId}:${row.product}`, product: row.product, quantity: remainder, workOrder: "Grup say\u0131m\u0131 \xB7 kesin proses konumu gerekli", source: "wip" });
  }
  const lots = seed.wipLots ?? [];
  for (const lot of lots.filter((lot2) => !closed.has(lot2.id) && lot2.availableQuantity > 0 && lot2.stage !== "delivered" && lot2.stage !== "scrapped")) {
    put({ id: lot.id, product: lot.product, quantity: lot.availableQuantity, workOrder: lot.workOrder ?? "", source: "wip", ...lot.stage === "on-hold" ? { onHold: true } : {} });
  }
  for (const machine of seed.machines.filter((m) => m.currentJob.product && m.currentJob.quantity > 0)) {
    put({ id: `current:${machine.id}`, product: machine.currentJob.product, quantity: machine.currentJob.quantity, workOrder: machine.currentJob.workOrder ?? "", source: "current-turning" });
  }
  for (const batch of result.batches.filter((b) => b.status === "planned" && b.quantity > 0)) {
    if (!batch.interruptionId && lots.some((lot) => lot.sourceBatchId === batch.id)) continue;
    put({ id: batch.id, product: batch.product, quantity: batch.quantity, workOrder: batch.workOrder ?? "", source: "turning-plan" });
  }
  if (seed.monthlyCustomerDemand) for (const entry of semiFinishedProduction(seed)) {
    const linked = lots.filter((l) => l.sourceHistoryEntryId === entry.id && l.stage !== "delivered" && l.stage !== "scrapped").reduce((sum, l) => sum + l.availableQuantity, 0);
    const assigned = lots.filter((l) => l.sourceHistoryEntryId === entry.id).reduce((n, l) => n + (byLot.get(l.id) ?? 0), 0);
    const remainder = entry.completedQuantity - linked - Math.max(0, (byEntry.get(entry.id) ?? 0) - assigned);
    if (remainder > 0) put({ id: `history:${entry.id}`, product: entry.product, quantity: remainder, workOrder: entry.workOrder, source: "wip" });
  }
  const datedIds = new Set(events.map((e) => e.id.replace(/^(route|batch|wip):/, "")));
  const undated = [...subjects.values()].filter((s) => !datedIds.has(s.id)).map((subject) => {
    const job = plan.jobs.find((j) => j.batchId === subject.id);
    const warnings = plan.warnings.filter((w) => w.batchId === subject.id || !w.batchId && w.product === subject.product);
    const machine = subject.source === "turning-plan" && pending.get(subject.id);
    const reasons = machine ? [{ code: "cpm-turning-not-started", message: machine + " i\xE7in planlanan ba\u015Flang\u0131\xE7 ge\xE7ti. CPM\u2019de Torna ba\u015Flamad\u0131. Tezg\xE2h\u0131 kontrol edin ve ba\u015Flang\u0131c\u0131 do\u011Frulay\u0131n." }] : subject.id.startsWith("stock-count:") ? [{ code: "stock-position", message: "Grup say\u0131m\u0131 miktar\u0131 korur; sevkiyat tarihi i\xE7in kesin proses konumu ve \u015Farj kayd\u0131 gerekir." }] : job?.readinessIssues?.length ? job.readinessIssues : warnings.length ? warnings.map((w) => ({ code: w.code, message: w.message })) : [{ code: "missing-schedule", message: "Rota tamamlanmad\u0131; proses, kabul veya kapasite bekleniyor." }];
    const forecast = subject.source === "turning-plan" || subject.source === "current-turning" ? filterTurningGoodPieces : filterSupplyGoodPieces;
    return { ...subject, quantity: forecast(seed, subject.product, subject.quantity, Boolean(lots.find((lot) => lot.id === subject.id && lot.stage === "delivery-ready")) || subject.id.startsWith("stock-count:warehouse:")), product: subject.product.trim().toUpperCase(), reasons };
  });
  return { events, undated, undatedQuantity: undated.reduce((sum, row) => sum + row.quantity, 0) };
}
function deliveryReadyQuantityByDate(seed, result, product, serial2) {
  return deliveryReadyQuantityFromEvents(seed, buildDeliveryReadinessEvents(seed, result), product, serial2);
}
function deliveryReadyQuantityFromEvents(seed, events, product, serial2) {
  const code2 = product.trim().toUpperCase();
  const dueDay = Math.floor(serial2);
  const openingStock = seed.customerDemand ? 0 : Math.max(0, seed.openingStock?.[code2] ?? 0);
  return openingStock + events.filter((event) => event.product === code2 && Math.floor(event.readyAt) <= dueDay).reduce((sum, event) => sum + event.quantity, 0);
}

// data/product-setup-families.json
var product_setup_families_default = {
  "center-pin": [
    "R902747824",
    "R902970729",
    "R902719738",
    "R902719052",
    "R902719743",
    "R902719740",
    "R902719739",
    "R902970277",
    "R902725682",
    "R902970039",
    "R902375400",
    "R902748350",
    "R902719742",
    "R902729941",
    "R902970964",
    "R902719741",
    "R902719765",
    "R902719764",
    "R902744004",
    "R902719763",
    "R902719766",
    "R902719767",
    "R902729695"
  ],
  piston: [
    "R902745143",
    "R902745138",
    "R902747620",
    "R902745121",
    "R902745149",
    "R902745145",
    "R902747621",
    "R902970515",
    "R902970275",
    "R902745163",
    "R902745169",
    "R902745119",
    "R902745133",
    "R902719812",
    "R902745116",
    "R902745129",
    "R902745135",
    "R902745117",
    "R902745123",
    "R902745127",
    "R902745161",
    "R902970516",
    "R902745147",
    "R902745131",
    "R902970513",
    "R902970276",
    "R902745165",
    "R902970862",
    "R902970233",
    "R902970514",
    "R902970517",
    "R902970863"
  ]
};

// lib/setup-families.ts
var FAMILY_VALUES = /* @__PURE__ */ new Set(["center-pin", "piston", "cubuk-filtre"]);
var catalog = { ...product_setup_families_default, "cubuk-filtre": [] };
var familyByProduct = /* @__PURE__ */ new Map();
for (const family of ["center-pin", "piston"]) {
  for (const rawProduct of catalog[family]) {
    const product = rawProduct.trim().toUpperCase();
    const existing = familyByProduct.get(product);
    if (existing && existing !== family) throw new Error(`${product} hem ${existing} hem ${family} setup ailesinde tan\u0131ml\u0131.`);
    familyByProduct.set(product, family);
  }
}
function normalizeProductSetupFamily(value) {
  return typeof value === "string" && FAMILY_VALUES.has(value) ? value : void 0;
}
function catalogProductSetupFamily(productCode) {
  return familyByProduct.get(productCode.trim().toUpperCase());
}
function resolvedProductSetupFamily(productCode, storedFamily) {
  return normalizeProductSetupFamily(storedFamily) ?? catalogProductSetupFamily(productCode);
}

// lib/process-placement-identity.ts
function processPlacementIdentities(seed, batchId, allowInheritance = true) {
  const identities = [batchId];
  const sourceBatchIds = /* @__PURE__ */ new Set();
  let lot = seed.wipLots?.find((item) => item.id === batchId);
  const visited = /* @__PURE__ */ new Set();
  while (allowInheritance && lot && !visited.has(lot.id)) {
    visited.add(lot.id);
    if (lot.sourceBatchId) sourceBatchIds.add(lot.sourceBatchId);
    if (lot.parentLotId) identities.push(lot.parentLotId);
    lot = seed.wipLots?.find((item) => item.id === lot.parentLotId);
  }
  identities.push(...sourceBatchIds);
  const machine = seed.machines?.find((item) => `current:${item.id}` === batchId);
  if (allowInheritance && machine?.currentJob.batchId) identities.push(machine.currentJob.batchId);
  return identities;
}

// lib/turning-queue-identity.ts
function reconcileTurningQueue(seed, batches) {
  const inspected = inspectTurningQueue(seed, batches);
  if (inspected.conflicts.length) throw new Error(inspected.conflicts[0].message);
  return inspected.reconciledBatches;
}
var identityKey = (value) => String(value ?? "").trim().toUpperCase();
var identityMessage = (batch) => `${batch.machineId} \xB7 ${batch.workOrder || batch.product}: mevcut \xFCretim/ar\u015Fiv ile kuyruktaki \u015Farj kimli\u011Fi belirsiz. \u0130\u015F emri ve \u015Farj kay\u0131tlar\u0131n\u0131 kontrol edin; i\u015Flem uygulanmad\u0131.`;
function inspectTurningQueue(seed, batches = seed.manualBatches ?? []) {
  const records = [
    ...seed.machines.filter((m) => m.currentJob.quantity > 0).map((m) => ({ kind: "current", id: m.id, chargeId: m.currentJob.batchId, machineId: m.id, product: m.currentJob.product, workOrder: m.currentJob.workOrder, quantity: m.currentJob.originalQuantity ?? m.currentJob.quantity })),
    ...(seed.productionHistory ?? []).filter((h) => (!h.process || h.process === "turning") && h.inventoryStatus !== "voided" && !h.interruptionIds?.length).map((h) => ({ kind: "history", id: h.id, chargeId: h.sourceBatchId === h.id ? void 0 : h.sourceBatchId, machineId: h.machineId, product: h.product, workOrder: h.workOrder, quantity: h.originalQuantity, status: h.inventoryStatus })),
    ...(seed.wipLots ?? []).filter((l) => l.sourceBatchId && l.sourceBatchId !== l.sourceHistoryEntryId && !seed.productionHistory?.some((h) => h.id === l.sourceHistoryEntryId && h.inventoryStatus === "voided")).map((l) => ({ kind: "wip", id: l.id, chargeId: l.sourceBatchId, machineId: "", product: l.product, workOrder: l.workOrder, quantity: l.originalQuantity, status: l.stage }))
  ];
  const conflicts = [];
  const reconciledBatches = batches.filter((batch) => {
    const duplicates = batches.filter((b) => b.id === batch.id);
    const exact = records.filter((r) => r.chargeId && r.chargeId === batch.id);
    const legacy = records.filter((r) => !r.chargeId && identityKey(r.workOrder) && identityKey(r.workOrder) === identityKey(batch.workOrder) && identityKey(r.product) === identityKey(batch.product));
    let reason;
    let evidence = [];
    if (duplicates.length > 1) {
      reason = "duplicate-queue-id";
      evidence = duplicates.map((b) => ({ kind: "queue", id: b.id, machineId: b.machineId, product: b.product, workOrder: b.workOrder ?? "", quantity: b.quantity }));
    } else if (exact.length) {
      if (exact.some((r) => identityKey(r.product) !== identityKey(batch.product))) {
        reason = "product-mismatch";
        evidence = exact;
      } else return false;
    } else if (!hasProtectedProductionRemainder(seed, batch.id, batch.interruptionId) && legacy.length) {
      const candidates = batches.filter((b) => identityKey(b.workOrder) === identityKey(batch.workOrder) && identityKey(b.product) === identityKey(batch.product));
      if (legacy.length !== 1 || candidates.length !== 1 || legacy[0].quantity !== batch.quantity || legacy[0].machineId !== batch.machineId) {
        reason = "legacy-ambiguous";
        evidence = legacy;
      } else return false;
    }
    if (reason && reason !== "duplicate-queue-id") evidence.push({ kind: "queue", id: batch.id, machineId: batch.machineId, product: batch.product, workOrder: batch.workOrder ?? "", quantity: batch.quantity, status: batch.locked ? "locked" : batch.status });
    if (reason) conflicts.push({ batchId: batch.id, machineId: batch.machineId, product: batch.product, workOrder: batch.workOrder ?? "", message: identityMessage(batch), reason, records: evidence.map((r) => ({ kind: r.kind, id: r.id, machineId: r.machineId, product: r.product, workOrder: r.workOrder, quantity: r.quantity, ...r.status ? { status: r.status } : {} })) });
    return true;
  });
  return { conflicts, reconciledBatches };
}

// lib/planning.ts
function shortageExtraChargePolicyForSeed(seed) {
  return normalizeShortageExtraChargePolicy(seed.activePlanRun?.shortageExtraCharge);
}
function normalizeShortageExtraChargePolicy(policy) {
  const normalized = policy ?? { enabled: true, thresholdPercent: 50 };
  if (!Number.isFinite(normalized.thresholdPercent) || normalized.thresholdPercent < 0 || normalized.thresholdPercent > 100) {
    throw new Error("Eksik \u015Farj e\u015Fi\u011Fi 0 ile 100 aras\u0131nda olmal\u0131d\u0131r.");
  }
  return { enabled: Boolean(normalized.enabled), thresholdPercent: normalized.thresholdPercent };
}
function diameterNumeric(value) {
  const match = value.replace(",", ".").match(/\d+(?:\.\d+)?/);
  return match ? Number(match[0]) : 0;
}
function excelSerialToDate(serial2) {
  return new Date(Date.UTC(1899, 11, 30) + serial2 * 864e5);
}
var excelDateFormatters = /* @__PURE__ */ new Map();
var MAX_EXCEL_DATE_FORMATTERS = 32;
function formatExcelDate(serial2, options) {
  if (!serial2 || !Number.isFinite(serial2)) return "\u2014";
  const formatOptions = { ...options ?? { day: "2-digit", month: "short", year: "numeric" }, timeZone: "UTC" };
  const key = JSON.stringify(Object.entries(formatOptions).sort(([left], [right]) => left.localeCompare(right)));
  let formatter = excelDateFormatters.get(key);
  if (!formatter) formatter = new Intl.DateTimeFormat("tr-TR", formatOptions);
  else excelDateFormatters.delete(key);
  excelDateFormatters.set(key, formatter);
  if (excelDateFormatters.size > MAX_EXCEL_DATE_FORMATTERS) excelDateFormatters.delete(excelDateFormatters.keys().next().value);
  return formatter.format(excelSerialToDate(serial2));
}
function shiftCount(value) {
  if (!Number.isFinite(value)) return 0;
  return Math.max(0, Math.min(3, Math.trunc(value)));
}
function machineDayCapacity(seed, machine, serialValue) {
  const serial2 = Math.floor(serialValue);
  const calendarEvents = seed.calendarEvents;
  if (calendarEvents && calendarEvents.length > 0) {
    let shiftOverride;
    for (let index = 0; index < calendarEvents.length; index += 1) {
      const event = calendarEvents[index];
      if (event.machineId !== machine.id || serial2 < Math.floor(event.start) || serial2 > Math.floor(event.end)) continue;
      if (event.kind === "maintenance") return { shifts: 0, kind: "maintenance", label: event.name || "Planl\u0131 bak\u0131m" };
      if (event.kind === "shift") shiftOverride = event;
    }
    if (shiftOverride) return { shifts: shiftCount(shiftOverride.shiftCount), kind: "shift", label: shiftOverride.name || "Vardiya de\u011Fi\u015Fikli\u011Fi" };
  }
  const holidays = seed.holidays;
  for (let index = 0; index < holidays.length; index += 1) {
    const item = holidays[index];
    if (Math.floor(item.serial) === serial2) {
      const shifts = shiftCount(item.workingShifts);
      return { shifts, kind: "holiday", label: shifts ? `${item.name} \xB7 ${shifts} vardiya` : item.name };
    }
  }
  if ((serial2 % 7 + 7) % 7 === 1) return { shifts: 0, kind: "sunday", label: "Pazar \xB7 \xFCretim yok" };
  const normalShifts = shiftCount(machine.shiftFactor);
  return { shifts: normalShifts, kind: "normal", label: `${normalShifts} vardiya` };
}
function normalizedDiameter(value) {
  return value.toUpperCase().replace("\xD8", "").replace(/MM/g, "").replace(/\s/g, "").replace(".", ",");
}
function isProductCode(value, seed) {
  return /^R.{7,}$/i.test(value.trim()) || seed?.productionArea === "cubuk-filtre" && seed.products.some((product) => product.product.toUpperCase() === value.trim().toUpperCase());
}
function unique(values) {
  return [...new Set(values)];
}
function machineCapacityFactor(machine) {
  return Number.isFinite(machine.capacityFactor) ? machine.capacityFactor : 1;
}
var DEFAULT_SETUP_SETTINGS = {
  model: "product-family",
  shiftHours: 8,
  sameDiameterHours: 1,
  differentDiameterHours: 3,
  sameFamilyDifferentDiameterHours: 2,
  crossFamilyHours: 5
};
function nonNegativeSetupValue(value, fallback) {
  return Number.isFinite(value) ? Math.max(0, Number(value)) : fallback;
}
function getSetupSettings(seed) {
  const source = seed.setupSettings ?? DEFAULT_SETUP_SETTINGS;
  const model = source.model === "diameter-only" ? "diameter-only" : "product-family";
  return {
    model,
    shiftHours: Math.max(1, Math.min(24, nonNegativeSetupValue(source.shiftHours, DEFAULT_SETUP_SETTINGS.shiftHours))),
    sameDiameterHours: nonNegativeSetupValue(source.sameDiameterHours, DEFAULT_SETUP_SETTINGS.sameDiameterHours),
    differentDiameterHours: nonNegativeSetupValue(source.differentDiameterHours, DEFAULT_SETUP_SETTINGS.differentDiameterHours),
    sameFamilyDifferentDiameterHours: nonNegativeSetupValue(source.sameFamilyDifferentDiameterHours, DEFAULT_SETUP_SETTINGS.sameFamilyDifferentDiameterHours),
    crossFamilyHours: nonNegativeSetupValue(source.crossFamilyHours, DEFAULT_SETUP_SETTINGS.crossFamilyHours)
  };
}
function productSetupFamily(seed, productCode) {
  const code2 = productCode.trim().toUpperCase();
  const storedFamily = seed.products.find((product) => product.product.trim().toUpperCase() === code2)?.setupFamily;
  return resolvedProductSetupFamily(code2, storedFamily);
}
function calculateSetup(seed, previousProduct, previousDiameter, nextProduct, nextDiameter, machineId) {
  const configured = seed.products.find((p) => p.product === nextProduct);
  if (configured?.turningSetupMinutes) {
    const minutes = configured.turningSetupMinutes[machineId ?? ""];
    if (!Number.isFinite(minutes)) throw new Error(`${nextProduct} \xB7 ${machineId} setup s\xFCresi eksik.`);
    const previous2 = normalizedDiameter(previousDiameter);
    const next2 = normalizedDiameter(nextDiameter);
    const type = previousProduct === nextProduct ? "same-product" : previous2 && next2 && previous2 === next2 ? "same-diameter" : "different-diameter";
    return {
      hours: ((previousProduct === nextProduct ? 0 : minutes) + (configured.handlingMinutes ?? 0)) / 60,
      type,
      label: "Operasyon rotas\u0131 setup + i\u015F emri haz\u0131rl\u0131\u011F\u0131"
    };
  }
  const settings = getSetupSettings(seed);
  const previousCode = previousProduct.trim().toUpperCase();
  const nextCode = nextProduct.trim().toUpperCase();
  const previous = normalizedDiameter(previousDiameter);
  const next = normalizedDiameter(nextDiameter);
  if (previousCode && nextCode && previousCode === nextCode) return { hours: 0, type: "same-product", label: "Ayn\u0131 \xFCr\xFCn \xB7 setup yok" };
  if (settings.model === "product-family" && previousCode && nextCode) {
    const previousFamily = productSetupFamily(seed, previousCode);
    const nextFamily = productSetupFamily(seed, nextCode);
    if (previousFamily && nextFamily && previousFamily !== nextFamily) {
      return { hours: settings.crossFamilyHours, type: "cross-family", label: "Center Pin \u2194 piston ge\xE7i\u015Fi" };
    }
    if (previous && next && previous === next) return { hours: settings.sameDiameterHours, type: "same-diameter", label: "Farkl\u0131 \xFCr\xFCn \xB7 ayn\u0131 \xE7ap" };
    if (previousFamily && nextFamily && previousFamily === nextFamily) {
      return { hours: settings.sameFamilyDifferentDiameterHours, type: "same-family", label: "Ayn\u0131 aile \xB7 farkl\u0131 \xE7ap" };
    }
  }
  if (previous && next && previous === next) return { hours: settings.sameDiameterHours, type: "same-diameter", label: "Ayn\u0131 \xE7ap setup" };
  return { hours: settings.differentDiameterHours, type: "different-diameter", label: "Farkl\u0131 \xE7ap / ba\u015Flang\u0131\xE7 setup" };
}
function machineRunHours(seed, machine, productCode, quantity2) {
  const shiftRate = machine.rates[productCode.toUpperCase()] ?? 0;
  const hourlyRate = shiftRate / getSetupSettings(seed).shiftHours * machineCapacityFactor(machine);
  return hourlyRate > 0 ? quantity2 / hourlyRate : Number.POSITIVE_INFINITY;
}
function addMachineCapacityHours(seed, machine, startValue, hoursValue, capacityAt) {
  let cursor = Math.max(0, startValue);
  let remaining = Math.max(0, hoursValue);
  let actualStart = 0;
  let guard = 0;
  const shiftHours = getSetupSettings(seed).shiftHours;
  while (remaining > 0 || !actualStart) {
    const day = Math.floor(cursor);
    const capacityHours = (capacityAt ? capacityAt(day) : machineDayCapacity(seed, machine, day)).shifts * shiftHours;
    const windowStart = day;
    const windowEnd = day + capacityHours / 24;
    if (capacityHours <= 0 || cursor >= windowEnd - 1e-8) {
      cursor = day + 1;
      guard += 1;
      if (guard > 36600) throw new Error(`${machine.id} i\xE7in \xE7al\u0131\u015F\u0131labilir takvim saati bulunamad\u0131.`);
      continue;
    }
    cursor = Math.max(cursor, windowStart);
    if (!actualStart) actualStart = cursor;
    if (remaining <= 0) break;
    const availableHours = Math.max(0, (windowEnd - cursor) * 24);
    const consumed = Math.min(remaining, availableHours);
    cursor += consumed / 24;
    remaining -= consumed;
    if (remaining > 1e-8) cursor = day + 1;
    guard += 1;
    if (guard > 36600) throw new Error(`${machine.id} i\xE7in \xE7al\u0131\u015F\u0131labilir takvim saati bulunamad\u0131.`);
  }
  return { start: actualStart, end: Math.round((cursor + machine.finishOffset) * 1e6) / 1e6 };
}
function machineCapacityHoursBetween(seed, machine, startValue, endValue) {
  const start = Math.max(0, startValue);
  const end = Math.max(start, endValue);
  const shiftHours = getSetupSettings(seed).shiftHours;
  let total = 0;
  for (let day = Math.floor(start); day <= Math.floor(end); day += 1) {
    const capacityHours = machineDayCapacity(seed, machine, day).shifts * shiftHours;
    if (capacityHours <= 0) continue;
    const windowStart = day;
    const windowEnd = day + capacityHours / 24;
    total += Math.max(0, Math.min(end, windowEnd) - Math.max(start, windowStart)) * 24;
  }
  return total;
}
var RESTRICTED_MACHINE_IDS = /* @__PURE__ */ new Set(["C-03", "C-04", "C-11", "C-12", "C-15", "C-16", "C-17"]);
var LARGE_DIAMETER_BLOCKED = /* @__PURE__ */ new Set(["C-01", "C-02", "C-04", "C-05"]);
function isMachineEligibleForProduct(seed, machineId, productCode) {
  if (!turningEnabled(seed.processMasterData, productCode)) return false;
  const code2 = productCode.toUpperCase();
  const product = seed.products.find((item) => item.product.toUpperCase() === code2);
  if (!product) return false;
  if (seed.productionArea === "cubuk-filtre" && !Number.isFinite(product.turningSetupMinutes?.[machineId])) return false;
  if (product.inactiveMachineIds?.includes(machineId)) return false;
  const preference = seed.preferences.find((rule) => rule.key.toUpperCase() === code2);
  if (preference) return preference.machines.includes(machineId);
  if (diameterNumeric(product.diameter) >= 25.5 && LARGE_DIAMETER_BLOCKED.has(machineId)) return false;
  if (!RESTRICTED_MACHINE_IDS.has(machineId)) return true;
  return seed.restrictions.some((rule) => rule.machineId === machineId && rule.product.toUpperCase() === code2);
}
function semiFinishedProduction(seed) {
  return (seed.productionHistory ?? []).filter((entry) => (entry.inventoryStatus ?? "semi-finished") === "semi-finished");
}
function usableProductionHistory(seed) {
  const held = productionHolds(seed);
  const { byEntry } = shipmentStock(seed);
  return semiFinishedProduction(seed).map((entry) => {
    const unavailable = (held.get(entry.id) ?? 0) + (byEntry.get(entry.id) ?? 0);
    return unavailable ? { ...entry, completedQuantity: Math.max(0, entry.completedQuantity - unavailable) } : entry;
  }).filter((entry) => entry.completedQuantity > 0);
}
function currentJobRouteIdentity(machine) {
  const job = machine.currentJob;
  return JSON.stringify(job.batchId ? [machine.id, job.batchId, job.product] : [machine.id, job.product, job.workOrder, job.start, job.originalQuantity ?? job.quantity]);
}
var FILTER_309 = "F.00V.P01.309";
function inputDateSerial(value) {
  return value ? (Date.parse(`${value}T00:00:00Z`) - Date.UTC(1899, 11, 30)) / 864e5 : 0;
}
function orderDeliveryMilestones(order) {
  if (!order.allowPartial) return [];
  const milestones = order.deliveryMilestones?.length ? order.deliveryMilestones : order.partialDeliveryQuantity > 0 && order.partialDeliveryDate ? [{ id: "legacy-partial", quantity: order.partialDeliveryQuantity, date: order.partialDeliveryDate }] : [];
  return milestones.map((milestone, index) => ({
    id: milestone.id || `delivery-${index + 1}`,
    quantity: Math.max(0, Math.trunc(Number(milestone.quantity) || 0)),
    date: milestone.date || ""
  })).sort((left, right) => left.date.localeCompare(right.date) || left.quantity - right.quantity);
}
function productionQuantityByDate(seed, batches, product, serial2, readinessEvents, history) {
  if (seed.productionArea === "cubuk-filtre" && seed.monthlyCustomerDemand) return readinessEvents ? deliveryReadyQuantityFromEvents(seed, readinessEvents, product, serial2) : deliveryReadyQuantityByDate(seed, { batches }, product, serial2);
  const code2 = product.toUpperCase();
  const dueDay = Math.floor(serial2);
  const openingStock = seed.customerDemand ? 0 : Math.max(0, seed.openingStock?.[code2] ?? 0);
  const completed = (history ?? usableProductionHistory(seed)).filter((entry) => entry.product.toUpperCase() === code2 && Math.floor(turningDeliveryReadyAt(entry.completedAt)) <= dueDay).reduce((sum, entry) => sum + entry.completedQuantity, 0);
  const current = seed.machines.filter((machine) => machine.currentJob.product.toUpperCase() === code2 && Math.floor(turningDeliveryReadyAt(machine.currentJob.end)) <= dueDay).reduce((sum, machine) => sum + machine.currentJob.quantity, 0);
  const planned = batches.filter((batch) => batch.status === "planned" && batch.product.toUpperCase() === code2 && Math.floor(turningDeliveryReadyAt(batch.end)) <= dueDay).reduce((sum, batch) => sum + batch.quantity, 0);
  return openingStock + completed + current + planned;
}
function productionQuantityByTurningDate(seed, batches, product, serial2, history) {
  const code2 = product.toUpperCase();
  const dueDay = Math.floor(serial2);
  const openingStock = seed.customerDemand ? 0 : Math.max(0, seed.openingStock?.[code2] ?? 0);
  const completed = (history ?? usableProductionHistory(seed)).filter((entry) => entry.product.toUpperCase() === code2 && Math.floor(entry.completedAt) <= dueDay).reduce((sum, entry) => sum + entry.completedQuantity, 0);
  const current = seed.machines.filter((machine) => machine.currentJob.product.toUpperCase() === code2 && Math.floor(machine.currentJob.end) <= dueDay).reduce((sum, machine) => sum + machine.currentJob.quantity, 0);
  const planned = batches.filter((batch) => batch.status === "planned" && batch.product.toUpperCase() === code2 && Math.floor(batch.end) <= dueDay).reduce((sum, batch) => sum + batch.quantity, 0);
  return openingStock + completed + current + planned;
}
function buildOrderSupply(seed, batches, history) {
  const isFilter = seed.productionArea === "cubuk-filtre";
  const needsHistory = !isFilter || !seed.monthlyCustomerDemand && seed.orders.some((order) => inputDateSerial(order.dueDate));
  return {
    filter: isFilter ? indexFilterSupply(seed, batches) : void 0,
    history: history ?? (seed.orders.length && needsHistory ? usableProductionHistory(seed) : void 0)
  };
}
function orderProductionBreakdown(seed, batches, order, readinessEvents, supply = buildOrderSupply(seed, batches)) {
  const code2 = order.product.toUpperCase();
  const { filter, history } = supply;
  const totals = filter?.byProduct.get(code2);
  const existingTotal = filter ? totals?.existing ?? 0 : (seed.processStockSettings?.opening ?? []).filter((row) => row.product === code2).reduce((sum, row) => sum + filterSupplyGoodPieces(seed, row.product, row.quantity, row.groupId === "warehouse"), 0) + (seed.customerDemand ? 0 : Math.max(0, seed.openingStock?.[code2] ?? 0)) + (history ?? usableProductionHistory(seed)).filter((entry) => entry.product.toUpperCase() === code2).reduce((sum, entry) => sum + filterHistoryGoodPieces(seed, entry), 0) + seed.machines.filter((machine) => machine.currentJob.product.toUpperCase() === code2).reduce((sum, machine) => sum + filterSupplyGoodPieces(seed, machine.currentJob.product, machine.currentJob.quantity), 0);
  const plannedTotal = filter ? totals?.planned ?? 0 : batches.filter((batch) => batch.status === "planned" && batch.product.toUpperCase() === code2).reduce((sum, batch) => sum + filterSupplyGoodPieces(seed, batch.product, batch.quantity), 0);
  const dueSerial = inputDateSerial(order.dueDate);
  const onTimeTotal = dueSerial ? seed.productionArea === "cubuk-filtre" && seed.activePlanRun?.optimizationGoal === "coarse" && !seed.monthlyCustomerDemand ? productionQuantityByTurningDate(seed, batches, order.product, dueSerial, history) : productionQuantityByDate(seed, batches, order.product, dueSerial, readinessEvents, history) : null;
  const productOrders = seed.orders.filter((item) => item.product.toUpperCase() === code2).sort((a, b) => (a.dueDate || "9999").localeCompare(b.dueDate || "9999") || a.sourceRow - b.sourceRow || a.id.localeCompare(b.id));
  const position = productOrders.findIndex((item) => item.id === order.id);
  const priorDemand = productOrders.slice(0, Math.max(0, position)).reduce((sum, item) => sum + item.quantity, 0);
  const limit = position === productOrders.length - 1 || position < 0 ? Number.POSITIVE_INFINITY : order.quantity;
  const allocated = (total) => Math.min(limit, Math.max(0, total - priorDemand));
  const existingProduction = allocated(existingTotal);
  const newlyPlanned = allocated(existingTotal + plannedTotal) - existingProduction;
  const onTimePlanned = onTimeTotal === null ? null : allocated(onTimeTotal);
  return {
    existingProduction,
    newlyPlanned,
    onTimePlanned,
    onTimeDifference: onTimePlanned === null ? null : onTimePlanned - order.quantity
  };
}
function manualMachineAllowed(seed, machineId, productCode, _diameter) {
  const machine = seed.machines.find((item) => item.id === machineId);
  if (!machine?.active) return false;
  return isMachineEligibleForProduct(seed, machineId, productCode);
}
function scenarioResultFromBatches(seed, batches) {
  const machinesByProduct = /* @__PURE__ */ new Map();
  for (const batch of batches.filter((item) => item.status === "planned")) {
    const code2 = batch.product.toUpperCase();
    machinesByProduct.set(code2, unique([...machinesByProduct.get(code2) ?? [], batch.machineId]));
  }
  const orderSupply = seed.orders.length ? buildOrderSupply(seed, batches) : void 0;
  const readinessEvents = seed.productionArea === "cubuk-filtre" && seed.monthlyCustomerDemand && seed.orders.some((order) => inputDateSerial(order.dueDate)) ? buildDeliveryReadinessEvents(seed, { batches }, void 0, void 0, orderSupply?.filter?.byId) : void 0;
  const orders = seed.orders.map((order) => {
    const code2 = order.product.toUpperCase();
    const breakdown = orderProductionBreakdown(seed, batches, order, readinessEvents, orderSupply);
    const planned2 = breakdown.existingProduction + breakdown.newlyPlanned;
    return { ...order, planned: planned2, difference: planned2 - order.quantity, ...breakdown, assignedMachines: machinesByProduct.get(code2) ?? order.savedMachines };
  });
  const demand = orders.reduce((sum, order) => sum + order.quantity, 0);
  const planned = orders.reduce((sum, order) => sum + order.planned, 0);
  const plannedBatches = batches.filter((batch) => batch.status === "planned");
  return {
    state: "planned",
    batches,
    orders,
    createdAt: (/* @__PURE__ */ new Date()).toISOString(),
    planRun: seed.activePlanRun,
    summary: {
      demand,
      planned,
      shortage: orders.reduce((sum, order) => sum + Math.max(0, -order.difference), 0),
      overproduction: orders.reduce((sum, order) => sum + Math.max(0, order.difference), 0),
      plannedBatchCount: new Set(plannedBatches.map((batch) => batch.sharedCharge?.id ?? batch.id)).size,
      unplannedBatchCount: batches.filter((batch) => batch.status === "unplanned").length,
      totalSetupHours: plannedBatches.reduce((sum, batch) => sum + (batch.setupHours ?? 0), 0),
      completion: Math.max(0, ...plannedBatches.map((batch) => batch.end)),
      machinesUsed: new Set(plannedBatches.map((batch) => batch.machineId)).size
    }
  };
}
function withoutObsoletePlanRollForward(batch) {
  const { rolledForwardFrom: _rolledForwardFrom, rolledForwardAt: _rolledForwardAt, ...recordedBatch } = batch;
  return recordedBatch;
}
function recalculateManualScenario(seed, sourceBatches, options = { allowPlanEndOverflow: true }) {
  return scenarioResultFromBatches(seed, recalculateManualBatches(seed, sourceBatches, options));
}
function alignFilterFinishes(seed, rows, allowOverflow) {
  if (seed.productionArea !== "cubuk-filtre" || seed.machines.length < 2) return;
  const groups = /* @__PURE__ */ new Map();
  const queues = new Map(seed.machines.map((m) => [m.id, { machine: m, rows: [], cursor: 0, end: 0 }]));
  for (const row of rows) {
    if (row.status !== "planned") continue;
    queues.get(row.machineId)?.rows.push(row);
    if (row.product !== FILTER_309 || !row.sharedCharge?.id) continue;
    const key = row.sharedCharge.id;
    groups.set(key, [...groups.get(key) ?? [], row]);
  }
  const spread = (items) => Math.max(...items.map((b) => b.end)) - Math.min(...items.map((b) => b.end));
  for (const [id, group] of groups) {
    if (group.length < 2 || group.some((b) => b.locked || hasRecordedTurningProduction(seed, b) || hasProtectedProductionRemainder(seed, b.id, b.interruptionId))) groups.delete(id);
  }
  if (![...groups.values()].some((g) => spread(g) > 3 / 24 + 1e-8)) return;
  for (const q of queues.values()) q.rows.sort((a, b) => a.planColumn - b.planColumn);
  const delay = (row, start, target) => {
    const { machine } = queues.get(row.machineId);
    const hours = (row.setupHours ?? 0) + (row.runHours ?? machineRunHours(seed, machine, row.product, row.quantity));
    const at = (value) => addMachineCapacityHours(seed, machine, value, hours);
    let next = at(start);
    if (target !== void 0 && next.end < target) {
      let low = start, high = target;
      let after = at(high);
      for (let i = 0; i < 40 && high - low > 1e-9; i++) {
        const mid = (high + low) / 2;
        const candidate = at(mid);
        if (candidate.end <= target) {
          low = mid;
          next = candidate;
        } else {
          high = mid;
          after = candidate;
        }
      }
      if (target - next.end > 3 / 24 + 1e-8) next = after;
    }
    if (row.locked || hasRecordedTurningProduction(seed, row) || hasProtectedProductionRemainder(seed, row.id, row.interruptionId))
      throw new Error(`${row.machineId} \xB7 ${row.product} i\xE7in korunan \xFCretimin zaman\u0131 de\u011Fi\u015Ftirilemez.`);
    if (!allowOverflow && next.end >= Math.floor(machine.planEnd) + 1)
      throw new Error(`${row.machineId} \xB7 ${row.product} ortak biti\u015Fi plan penceresini a\u015F\u0131yor.`);
    row.start = next.start;
    row.end = next.end;
    if (target !== void 0) row.linkedStart = next.start;
  };
  let remaining = [...queues.values()].reduce((n, q) => n + q.rows.length, 0);
  while (remaining) {
    const before = remaining;
    for (const q of queues.values()) {
      const head = q.rows[q.cursor];
      if (!head) continue;
      const group = groups.get(head.sharedCharge?.id ?? "") ?? [head];
      if (!group.every((b) => {
        const queue = queues.get(b.machineId);
        return queue && queue.rows[queue.cursor] === b;
      })) continue;
      for (const b of group) {
        const end = queues.get(b.machineId).end;
        if (end > b.start + 1e-8) delay(b, end);
      }
      for (let attempt = 0; spread(group) > 3 / 24 + 1e-8; attempt++) {
        if (attempt >= 32) throw new Error("309 i\xE7in \xFC\xE7 saat i\xE7inde ortak biti\u015F bulunamad\u0131. Tezgah takvimlerini kontrol edin.");
        const latest = Math.max(...group.map((b) => b.end));
        for (const b of group) if (b.end < latest) delay(b, b.start, latest);
      }
      for (const b of group) {
        const queue = queues.get(b.machineId);
        queue.end = b.end;
        queue.cursor++;
        remaining--;
      }
    }
    if (remaining === before) throw new Error("309 ortak \u015Farjlar\u0131n\u0131n tezgah s\u0131ralar\u0131 \xE7ak\u0131\u015F\u0131yor. Kuyruklar\u0131 kontrol edin.");
  }
}
function recalculateManualBatches(seed, sourceBatches, options = { allowPlanEndOverflow: true }) {
  sourceBatches = reconcileTurningQueue(seed, sourceBatches);
  const products = new Map(seed.products.map((product) => [product.product.toUpperCase(), product]));
  const queues = new Map(seed.machines.map((machine) => [machine.id, []]));
  for (const batch of sourceBatches.filter((item) => item.status === "planned" && item.quantity > 0)) {
    const trace = batch.workOrder?.trim() || batch.id;
    const lock = batch.locked ? "kilitli" : "kilitsiz";
    if (!queues.has(batch.machineId)) throw new Error(`${batch.product} \xB7 ${trace} \xB7 ${batch.machineId} \xB7 ${lock}: kay\u0131tl\u0131 tezgah bulunamad\u0131.`);
    queues.get(batch.machineId)?.push(withoutObsoletePlanRollForward(batch));
  }
  for (const queue of queues.values()) queue.sort((a, b) => a.planColumn - b.planColumn || a.sequence - b.sequence || a.id.localeCompare(b.id));
  const recalculated = [];
  const unplanned = sourceBatches.filter((item) => item.status === "unplanned").map(withoutObsoletePlanRollForward);
  for (const machine of seed.machines) {
    const queue = queues.get(machine.id) ?? [];
    let previousEnd = Math.max(machine.availableStart, machine.currentJob.end);
    let previousProduct = machine.currentJob.product;
    let previousDiameter = machine.currentJob.diameter;
    for (let index = 0; index < queue.length; index += 1) {
      const batch = queue[index];
      const trace = batch.workOrder?.trim() || batch.id;
      const context = `${batch.product} \xB7 ${trace} \xB7 ${machine.id} ${index + 1}. s\u0131ra \xB7 ${batch.locked ? "kilitli" : "kilitsiz"}`;
      const product = products.get(batch.product.toUpperCase());
      if (!product) throw new Error(`${context}: \xFCr\xFCn parametresi bulunamad\u0131.`);
      const pasifOnly = !manualMachineAllowed(seed, machine.id, batch.product, product.diameter) && machine.active && Boolean(product.inactiveMachineIds?.includes(machine.id)) && manualMachineAllowed({ ...seed, products: seed.products.map((item) => item === product ? { ...item, inactiveMachineIds: item.inactiveMachineIds?.filter((id) => id !== machine.id) } : item) }, machine.id, batch.product, product.diameter);
      if (!pasifOnly && !manualMachineAllowed(seed, machine.id, batch.product, product.diameter)) {
        throw new Error(`${context}: \xFCr\xFCn bu tezgahta \xFCretime izinli de\u011Fil. Parametreler\u2019de ${batch.product} \xD7 ${machine.id} uygunlu\u011Funu kontrol edin veya \u015Farj\u0131 uygun bir tezgaha ta\u015F\u0131y\u0131n.`);
      }
      const shiftRate = machine.rates[batch.product.toUpperCase()] ?? 0;
      const dailyRate = shiftRate * machine.shiftFactor * machineCapacityFactor(machine);
      if (dailyRate <= 0) throw new Error(`${context}: \xFCretim h\u0131z\u0131 tan\u0131ml\u0131 de\u011Fil.`);
      const setup = calculateSetup(seed, previousProduct, previousDiameter, batch.product, product.diameter, machine.id);
      const runHours = machineRunHours(seed, machine, batch.product, batch.quantity);
      const requestedStart = Math.max(
        previousEnd,
        Number.isFinite(batch.earliestStart) ? batch.earliestStart : 0,
        seed.monthlyCustomerDemand && Number.isFinite(batch.backwardNotBefore) ? batch.backwardNotBefore : 0,
        Number.isFinite(batch.linkedStart) ? batch.linkedStart : 0
      );
      const timeline = addMachineCapacityHours(seed, machine, requestedStart, setup.hours + runHours);
      const start = timeline.start;
      const end = timeline.end;
      if (start < machine.availableStart - 1e-8) {
        throw new Error(`${context}: hesaplanan tarih ${formatExcelDate(start)}\u2013${formatExcelDate(end)}; tezgah\u0131n m\xFCsaitlik tarihi ${formatExcelDate(machine.availableStart)}.`);
      }
      if (!options.allowPlanEndOverflow && end >= Math.floor(machine.planEnd) + 1) {
        throw new Error(`${context}: hesaplanan tarih ${formatExcelDate(start)}\u2013${formatExcelDate(end)}; ${machine.id} plan penceresi ${formatExcelDate(machine.availableStart)}\u2013${formatExcelDate(machine.planEnd)}.`);
      }
      recalculated.push({
        ...batch,
        sequence: batch.sequence,
        machineId: machine.id,
        diameter: normalizedDiameter(product.diameter),
        batchSize: product.batchSize,
        dailyRate,
        availableStart: machine.availableStart,
        planEnd: machine.planEnd,
        planColumn: 13 + index,
        start,
        end,
        reason: batch.reason,
        explanation: `Manuel plan: ${machine.id} kuyru\u011Funda ${index + 1}. s\u0131ra. ${setup.label}: ${setup.hours.toFixed(1)} saat; \xFCretim: ${runHours.toFixed(1)} saat.${pasifOnly ? ` Parametre incelemesi: ${batch.product} \xD7 ${machine.id} Pasif; bu i\u015F i\xE7in karar verin.` : ""}`,
        status: "planned",
        setupHours: setup.hours,
        setupType: setup.type,
        runHours
      });
      previousEnd = end;
      previousProduct = batch.product;
      previousDiameter = product.diameter;
    }
  }
  if (!options.deferAlignment) alignFilterFinishes(seed, recalculated, Boolean(options.allowPlanEndOverflow));
  return [...recalculated, ...unplanned].sort((a, b) => a.sequence - b.sequence);
}
function rollForwardUnfinishedProduction(seed, asOf = inputDateSerial(factoryDateInput()), options = {}) {
  if (!Number.isFinite(asOf) || asOf <= 0) throw new Error("Devreden i\u015Fler i\xE7in ge\xE7erli bir ba\u015Flang\u0131\xE7 tarihi se\xE7in.");
  const rollTurning = options.turning ?? true;
  const rollDownstream = options.downstream ?? true;
  const rolledMachineIds = [];
  const shiftHours = getSetupSettings(seed).shiftHours;
  for (const machine of rollTurning ? seed.machines : []) {
    const current = machine.currentJob;
    const remaining = current.remainingQuantity ?? current.quantity;
    const originalCurrentBoundary = isProductCode(current.product, seed) && remaining > 0 ? current.end : 0;
    const originalOperationalBoundary = Math.max(machine.operationalAvailableStart ?? machine.availableStart, originalCurrentBoundary);
    const planningWindowDays = Math.max(1, Math.floor(machine.planEnd) - Math.floor(originalOperationalBoundary));
    if (originalOperationalBoundary < asOf) {
      machine.planEnd = Math.max(machine.planEnd, Math.floor(asOf) + planningWindowDays);
    }
    const unfinishedPastJob = isProductCode(current.product, seed) && remaining > 0 && current.end < asOf;
    if (unfinishedPastJob) {
      current.rolledForwardFrom = current.rolledForwardFrom ?? current.end;
      current.rolledForwardAt = excelSerialToDate(asOf).toISOString();
      const configuredShiftRate = machine.rates[current.product.toUpperCase()] ?? 0;
      const configuredHourlyRate = configuredShiftRate > 0 ? configuredShiftRate / shiftHours * machineCapacityFactor(machine) : 0;
      const recordedHourlyRate = current.dailyRate > 0 ? current.dailyRate / (shiftHours * Math.max(1, machine.shiftFactor)) : 0;
      const hourlyRate = configuredHourlyRate || recordedHourlyRate;
      if (hourlyRate > 0 && machine.shiftFactor > 0) {
        const timeline = addMachineCapacityHours(seed, machine, asOf, remaining / hourlyRate);
        current.start = timeline.start;
        current.end = timeline.end;
      } else {
        current.start = asOf;
        current.end = asOf;
      }
      machine.availableStart = current.end;
      machine.operationalAvailableStart = current.end;
      rolledMachineIds.push(machine.id);
      continue;
    }
    const currentBoundary = isProductCode(current.product, seed) && remaining > 0 ? current.end : 0;
    const operational = machine.operationalAvailableStart ?? machine.availableStart;
    const floor = Math.max(asOf, operational, currentBoundary);
    machine.availableStart = floor;
    machine.operationalAvailableStart = floor;
  }
  for (const lot of rollDownstream ? seed.wipLots ?? [] : []) {
    const unfinished = lot.availableQuantity > 0 && lot.stage !== "delivery-ready" && lot.stage !== "delivered" && lot.stage !== "scrapped";
    if (!unfinished || lot.readyAt >= asOf) continue;
    lot.rolledForwardFrom = lot.rolledForwardFrom ?? lot.readyAt;
    lot.rolledForwardAt = excelSerialToDate(asOf).toISOString();
    lot.readyAt = asOf;
  }
  return rolledMachineIds;
}

// lib/process-lead-time.ts
var FILTER_WAIT_RESOURCE = "CF-BEKLEME";
function applyProcessLeadStages(seed, start, stages) {
  const resource = { id: FILTER_WAIT_RESOURCE, shiftFactor: seed.filterWaitShifts ?? 1, finishOffset: 0 };
  let cursor = start;
  for (const stage of stages ?? []) {
    if (!Number.isFinite(stage.days) || stage.days < 0 || stage.days > 366) throw new Error("Bekleme s\xFCresi 0\u2013366 g\xFCn aras\u0131nda olmal\u0131d\u0131r.");
    if (stage.days === 0) continue;
    if (stage.calendarMode && resource.shiftFactor === 0 && !seed.calendarEvents?.some((event) => event.machineId === FILTER_WAIT_RESOURCE && event.end >= Math.floor(cursor) && (event.shiftCount ?? 0) > 0) && !seed.holidays.some((holiday) => holiday.serial >= Math.floor(cursor) && (holiday.workingShifts ?? 0) > 0)) throw new Error("\xC7ubuk Filtre bekleme takviminde \xE7al\u0131\u015Fma vardiyas\u0131 yok.");
    if (stage.calendarMode === "workdays") {
      if (!Number.isInteger(stage.days) || stage.days < 0) throw new Error("Bekleme i\u015F g\xFCn\xFC pozitif tam say\u0131 veya s\u0131f\u0131r olmal\u0131d\u0131r.");
      const fraction = cursor - Math.floor(cursor);
      let day = Math.floor(cursor), remaining = stage.days, guard = 0;
      while (remaining > 0) {
        day++;
        if (machineDayCapacity(seed, resource, day).shifts > 0) remaining--;
        if (++guard > 36600) throw new Error("\xC7ubuk Filtre bekleme takviminde \xE7al\u0131\u015Fma g\xFCn\xFC bulunamad\u0131.");
      }
      cursor = day + fraction;
    } else if (stage.calendarMode === "workhours") {
      cursor = addMachineCapacityHours(seed, resource, cursor, stage.days * 24).end;
    } else cursor += stage.days;
  }
  return cursor;
}

// lib/process-flow.ts
function curve(seed, resource, start, end, setupHours, quantity2, capacityAt) {
  const windows = [];
  let setup = setupHours, hours = 0;
  if (end - start > 36600 || end <= start || quantity2 <= 0) return void 0;
  const shiftHours = getSetupSettings(seed).shiftHours;
  for (let day = Math.floor(start); day <= Math.floor(end); day += 1) {
    const shifts = (capacityAt ? capacityAt(day) : machineDayCapacity(seed, resource, day)).shifts;
    let left = Math.max(start, day);
    const right = Math.min(end, day + shifts * shiftHours / 24);
    const skipped = Math.min(setup, Math.max(0, right - left) * 24);
    setup -= skipped;
    left += skipped / 24;
    if (right > left) {
      windows.push({ start: left, end: right });
      hours += (right - left) * 24;
    }
  }
  if (hours <= 1e-8) return void 0;
  let before = 0;
  const rate = quantity2 / hours * 24;
  const segments = windows.map((window) => {
    const segment = { ...window, before, rate };
    before += (window.end - window.start) * rate;
    return segment;
  });
  return { segments, quantity: quantity2, start: windows[0].start, end: windows.at(-1).end };
}
function produced(curve2, time) {
  if (time < curve2.start - 1e-10) return 0;
  if (time >= curve2.end) return curve2.quantity;
  const segment = curve2.segments.find((item) => time <= item.end) ?? curve2.segments.at(-1);
  return Math.min(curve2.quantity, segment.before + Math.max(0, time - segment.start) * segment.rate);
}
function noStarvation(supply, demand) {
  if (demand.start - 1e-10 >= supply.end && supply.quantity >= demand.quantity) return true;
  const covered = (time) => {
    if (time < demand.start - 1e-10 || time > demand.end + 1e-10) return true;
    const needed = Math.min(demand.quantity, produced(demand, time) + Math.min(1, demand.quantity));
    return !(produced(supply, time) + 1e-5 < needed);
  };
  for (const segment of supply.segments) {
    if (!covered(segment.start) || !covered(segment.end)) return false;
  }
  for (const segment of demand.segments) {
    if (!covered(segment.start) || !covered(segment.end)) return false;
  }
  for (const segment of demand.segments) {
    const time = segment.start + (demand.quantity - Math.min(1, demand.quantity) - segment.before) / segment.rate;
    if (time >= segment.start && time <= segment.end && produced(supply, time) + 1e-5 < demand.quantity) return false;
  }
  return true;
}
function dynamicFlowTiming(seed, calendarSeed, resource, predecessor, requestedStart, setupHours, runHours, quantity2, targetMinutes) {
  const machine = { id: resource.id, shiftFactor: resource.defaultShifts, finishOffset: 0 };
  const capacities = /* @__PURE__ */ new Map();
  const capacityAt = (day) => {
    let value = capacities.get(day);
    if (!value) {
      value = machineDayCapacity(calendarSeed, machine, day);
      capacities.set(day, value);
    }
    return value;
  };
  const schedule = (start) => addMachineCapacityHours(calendarSeed, machine, start, setupHours + runHours, capacityAt);
  const targetEnd = predecessor.end + targetMinutes / 1440;
  const upstream = predecessor.process === "turning" ? seed.machines.find((item) => item.id === predecessor.resourceId) : seed.processMasterData?.resources.find((item) => item.id === predecessor.resourceId);
  const upstreamCalendar = predecessor.resourceId.startsWith("B-01-") ? { ...seed, calendarEvents: seed.calendarEvents?.map((event) => event.machineId === "B-01" ? { ...event, machineId: predecessor.resourceId } : event) } : seed;
  const supply = upstream && !predecessor.current && !(predecessor.process === "turning" && predecessor.source === "current-turning") && !predecessor.actual && predecessor.quantity === quantity2 ? curve(upstreamCalendar, { id: upstream.id, shiftFactor: "shiftFactor" in upstream ? upstream.shiftFactor : upstream.defaultShifts }, predecessor.start, predecessor.end, predecessor.setupHours, quantity2) : void 0;
  if (!supply) return { ...schedule(Math.max(requestedStart, predecessor.end)), targetEnd, reason: "\xD6nceki prosesin g\xFCvenilir par\xE7a \xE7\u0131k\u0131\u015F e\u011Frisi yok; kay\u0131tl\u0131 biti\u015F sonras\u0131 g\xFCvenli ba\u015Flang\u0131\xE7 kullan\u0131ld\u0131." };
  const safe = (start) => {
    const timing = schedule(start);
    const consumption = curve(calendarSeed, machine, timing.start, timing.end, setupHours, quantity2, capacityAt);
    return !!consumption && noStarvation(supply, consumption);
  };
  let left = Math.max(requestedStart, predecessor.start), right = Math.max(left, predecessor.end);
  if (!safe(left)) {
    for (let iteration = 0; iteration < 36; iteration += 1) {
      const middle = (left + right) / 2;
      if (safe(middle)) right = middle;
      else left = middle;
    }
    left = right;
  }
  const earliest = schedule(left + 1e-8);
  if (earliest.end > targetEnd + 1e-6) return { ...earliest, targetEnd, reason: "Hedef; par\xE7a beslemesi, setup, vardiya/bak\u0131m veya dolu kuyruk nedeniyle sa\u011Flanam\u0131yor. En erken kesintisiz ve g\xFCvenli biti\u015F g\xF6steriliyor." };
  right = Math.max(left, targetEnd);
  for (let iteration = 0; iteration < 36; iteration += 1) {
    const middle = (left + right) / 2;
    if (schedule(middle).end <= targetEnd + 1e-7) left = middle;
    else right = middle;
  }
  return { ...schedule(left), targetEnd };
}

// lib/process-completion-time.ts
var SERIAL_EPOCH = Date.UTC(1899, 11, 30);

// lib/cpm-provenance.ts
var VALID_SOURCES = /* @__PURE__ */ new Set(["cpm-auto", "cpm-assisted", "manual"]);
function isValidScalar(value) {
  if (typeof value === "number") return Number.isFinite(value);
  if (typeof value === "string") return value.length <= 200;
  return false;
}
function isValidTimestamp(value) {
  return typeof value === "string" && value.length > 0 && value.length <= 64 && Number.isFinite(Date.parse(value));
}
function cleanOptionalText(value, maxLen) {
  if (value === void 0) return void 0;
  if (typeof value !== "string" || value.length > maxLen) {
    throw new Error("CPM kaynak metni ge\xE7ersiz.");
  }
  return value;
}
function validateCpmFieldProvenance(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    throw new Error("CPM kaynak bilgisi ge\xE7ersiz.");
  }
  const obj = value;
  const allowedKeys = /* @__PURE__ */ new Set(["source", "cpmCapturedAt", "cpmValue", "manualEditedAt", "manualEditedBy", "previousManualEntry"]);
  for (const key of Object.keys(obj)) {
    if (!allowedKeys.has(key)) throw new Error("CPM kaynak bilgisinde beklenmeyen alan var.");
  }
  if (typeof obj.source !== "string" || !VALID_SOURCES.has(obj.source)) {
    throw new Error("CPM kaynak t\xFCr\xFC ge\xE7ersiz.");
  }
  if (obj.cpmCapturedAt !== void 0 && !isValidTimestamp(obj.cpmCapturedAt)) {
    throw new Error("CPM okuma zaman\u0131 ge\xE7ersiz.");
  }
  if (obj.cpmValue !== void 0 && !isValidScalar(obj.cpmValue)) {
    throw new Error("CPM kaynak de\u011Feri ge\xE7ersiz.");
  }
  if (obj.manualEditedAt !== void 0 && !isValidTimestamp(obj.manualEditedAt)) {
    throw new Error("Manuel d\xFCzenleme zaman\u0131 ge\xE7ersiz.");
  }
  const manualEditedBy = cleanOptionalText(obj.manualEditedBy, 120);
  let previousManualEntry;
  if (obj.previousManualEntry !== void 0) {
    const prev = obj.previousManualEntry;
    if (!prev || typeof prev !== "object" || Array.isArray(prev)) {
      throw new Error("\xD6nceki manuel giri\u015F bilgisi ge\xE7ersiz.");
    }
    const prevObj = prev;
    const prevAllowed = /* @__PURE__ */ new Set(["value", "enteredAt", "enteredBy", "note", "supersededAt"]);
    for (const key of Object.keys(prevObj)) {
      if (!prevAllowed.has(key)) throw new Error("\xD6nceki manuel giri\u015F bilgisinde beklenmeyen alan var.");
    }
    if (!isValidScalar(prevObj.value) || !isValidTimestamp(prevObj.enteredAt)) {
      throw new Error("\xD6nceki manuel giri\u015F de\u011Feri veya zaman\u0131 ge\xE7ersiz.");
    }
    if (prevObj.supersededAt !== void 0 && !isValidTimestamp(prevObj.supersededAt)) {
      throw new Error("\xD6nceki manuel giri\u015F de\u011Fi\u015Fim zaman\u0131 ge\xE7ersiz.");
    }
    previousManualEntry = {
      value: prevObj.value,
      enteredAt: prevObj.enteredAt,
      ...cleanOptionalText(prevObj.enteredBy, 120) !== void 0 ? { enteredBy: prevObj.enteredBy } : {},
      ...cleanOptionalText(prevObj.note, 200) !== void 0 ? { note: prevObj.note } : {},
      ...prevObj.supersededAt !== void 0 ? { supersededAt: prevObj.supersededAt } : {}
    };
  }
  return {
    source: obj.source,
    ...obj.cpmCapturedAt !== void 0 ? { cpmCapturedAt: obj.cpmCapturedAt } : {},
    ...obj.cpmValue !== void 0 ? { cpmValue: obj.cpmValue } : {},
    ...obj.manualEditedAt !== void 0 ? { manualEditedAt: obj.manualEditedAt } : {},
    ...manualEditedBy !== void 0 ? { manualEditedBy } : {},
    ...previousManualEntry !== void 0 ? { previousManualEntry } : {}
  };
}

// lib/wip-ledger.ts
var terminalStages = /* @__PURE__ */ new Set(["delivered", "scrapped"]);
function isoNow(value) {
  return value ?? (/* @__PURE__ */ new Date()).toISOString();
}
function movementId(seed, recordedAt) {
  return `wip-move-${recordedAt.replace(/\D/g, "").slice(0, 17)}-${(seed.wipMovements ?? []).length + 1}`;
}
function lotId(seed, sourceId) {
  const base = `wip-${sourceId}`;
  if (!(seed.wipLots ?? []).some((lot) => lot.id === base)) return base;
  let ordinal = 2;
  while ((seed.wipLots ?? []).some((lot) => lot.id === `${base}-${ordinal}`)) ordinal += 1;
  return `${base}-${ordinal}`;
}
function appendMovement(seed, movement) {
  const value = { ...movement, id: movementId(seed, movement.recordedAt) };
  seed.wipMovements = [...seed.wipMovements ?? [], value].slice(-2e3);
  return value;
}
function addWipWaitWorkdays(seed, startValue, workdaysValue) {
  return addFactoryWorkdays(seed, startValue, workdaysValue);
}
function nextProcessForWipStage(stage) {
  if (stage === "quality-hold" || stage === "drilling-queue") return "drilling";
  if (stage === "deburring-queue") return "deburring";
  if (stage === "washing-buffer" || stage === "gkm-buffer" || stage === "gkm-queue") return "gkm";
  return void 0;
}
function activeWipLots(seed) {
  return (seed.wipLots ?? []).filter((lot) => lot.availableQuantity > 0 && !terminalStages.has(lot.stage));
}
function turningReadyAt(seed, completedAt, family, applyCurrentFlow) {
  if (!applyCurrentFlow) return addWipWaitWorkdays(seed, completedAt, 1);
  const rule = flowRule(seed, family, "turning", "drilling");
  if (rule) return rule.mode === "static" ? addDepartmentWorkMinutes(seed, completedAt, rule.minutes) : completedAt;
  return addWipWaitWorkdays(seed, completedAt, processWaitWorkdays(seed, "turning"));
}
function registerTurningCompletion(seed, history, recordedAt = history.archivedAt, applyCurrentFlow = true) {
  const existing = (seed.wipLots ?? []).find((lot) => lot.sourceHistoryEntryId === history.id && !lot.parentLotId);
  if (existing) return existing;
  const product = processMasterDataForProduct(seed.processMasterData, history.product);
  if (!product || history.process !== "turning" || history.completedQuantity <= 0 || history.inventoryStatus !== "semi-finished") return void 0;
  const createdAt = isoNow(recordedAt);
  const created = {
    ...history.sharedCharge ? { sharedCharge: { ...history.sharedCharge } } : {},
    id: lotId(seed, history.id),
    interruptionIds: history.interruptionIds ? [...history.interruptionIds] : void 0,
    sourceHistoryEntryId: history.id,
    sourceBatchId: history.sourceBatchId,
    workOrder: history.workOrder.trim(),
    product: history.product.trim().toUpperCase(),
    family: product.family,
    originalQuantity: history.completedQuantity,
    availableQuantity: history.completedQuantity,
    deliveredQuantity: 0,
    scrappedQuantity: 0,
    stage: turningReadyAt(seed, history.completedAt, product.family, applyCurrentFlow) > history.completedAt ? "quality-hold" : "drilling-queue",
    nextProcess: "drilling",
    readyAt: turningReadyAt(seed, history.completedAt, product.family, applyCurrentFlow),
    completedSteps: [{
      process: "turning",
      resourceId: history.machineId,
      resourceName: history.machineName,
      start: history.start,
      end: history.completedAt,
      plannedStart: history.start,
      plannedEnd: history.plannedEnd,
      quantity: history.completedQuantity,
      recordedAt: createdAt
    }],
    createdAt,
    updatedAt: createdAt
  };
  if (product.route) applyCustomRouteProgress(seed, created, "turning", history.completedAt);
  if (applyCurrentFlow) applyCompletedFlow(seed, created, "turning", history.completedAt);
  seed.wipLots = [...seed.wipLots ?? [], created];
  appendMovement(seed, {
    lotId: created.id,
    kind: "created",
    quantity: created.availableQuantity,
    toStage: created.stage,
    occurredAt: history.completedAt,
    recordedAt: createdAt,
    note: "Torna tamamlanmas\u0131ndan otomatik yar\u0131 mam\xFCl kayd\u0131"
  });
  return created;
}
function hydrateWipFromProductionHistory(seed) {
  seed.wipLots = seed.wipLots ?? [];
  seed.wipMovements = seed.wipMovements ?? [];
  for (const entry of seed.productionHistory ?? []) registerTurningCompletion(seed, entry, entry.statusChangedAt || entry.archivedAt, false);
}
function applyCustomRouteProgress(seed, lot, process2, completedAt) {
  const product = processMasterDataForProduct(seed.processMasterData, lot.product);
  const route = effectiveProductRoute(product, lot.completedSteps.find((s) => s.process === "turning")?.resourceId);
  const next = route[route.indexOf(process2) + 1];
  if (next && next !== "turning") {
    const parameter = product.processes.find((item) => item.process === next);
    if (!parameter) throw new Error(`${lot.product} i\xE7in ${processLabel(next)} parametreleri tamamlanmal\u0131; mevcut \xFCretim korunuyor.`);
    const wait = product.family === "cubuk-filtre" ? parameter.waitWorkdaysBefore : processWaitWorkdays(seed, process2);
    lot.nextProcess = next;
    lot.stage = product.family === "cubuk-filtre" ? parameter.leadStages?.length ? "process-buffer" : "process-queue" : next === "drilling" ? wait > 0 ? "quality-hold" : "drilling-queue" : next === "deburring" ? "deburring-queue" : wait > 0 ? "gkm-buffer" : "gkm-queue";
    lot.readyAt = applyProcessLeadStages(seed, addWipWaitWorkdays(seed, completedAt, wait), parameter.leadStages);
  } else {
    lot.stage = "delivery-ready";
    delete lot.nextProcess;
    lot.readyAt = routedDeliveryReadyAt(seed, completedAt, lot.family, process2);
  }
}
function applyCompletedFlow(seed, lot, process2, completedAt) {
  const rule = flowRule(seed, lot.family, process2, lot.nextProcess ?? "delivery");
  if (!rule) return;
  lot.readyAt = rule.mode === "static" ? addDepartmentWorkMinutes(seed, completedAt, rule.minutes) : completedAt;
  if (lot.nextProcess === "drilling") lot.stage = lot.readyAt > completedAt ? "quality-hold" : "drilling-queue";
  if (lot.nextProcess === "gkm") lot.stage = lot.readyAt > completedAt ? "washing-buffer" : "gkm-queue";
}

// lib/process-route-state.ts
function describeProcessRoute(seed, job, warnings) {
  const product = processMasterDataForProduct(seed.processMasterData, job.product);
  if (!product) return { routeSteps: [], readinessIssues: [{ code: "missing-product", message: "\xDCr\xFCn rotas\u0131 bulunamad\u0131; miktar korunuyor." }] };
  const route = effectiveProductRoute(product, job.turningMachineId);
  const lot = seed.wipLots?.find((l) => l.id === job.wipLotId);
  const chargeId = job.source === "current-turning" ? seed.machines?.find((m) => m.id === job.turningMachineId)?.currentJob.batchId : job.batchId;
  const pause = seed.productionInterruptions?.find((p) => isProductionInterruption(p) && !p.completedAt && p.chargeId === chargeId);
  const partial = activeLotInterruptions(seed, lot).length > 0;
  const issues = [];
  const routeSteps = route.map((process2) => {
    const op = job.operations.find((o) => (o.recordedProcess ?? o.process) === process2);
    const base = { process: process2, quantity: job.quantity, operationId: op?.id, resourceId: op?.resourceId };
    if (op?.actual) return { ...base, state: "completed" };
    if (job.assumedCompletedProcesses?.includes(process2)) return { ...base, state: "completed", reason: "Yar\u0131 mam\xFCl grup sto\u011Fundan (\xF6nceki prosesler tamamlanm\u0131\u015F kabul edilerek) planland\u0131." };
    if (lot?.manualReceipt?.completedProcesses.includes(process2)) return { ...base, state: "completed", reason: lot.manualReceipt.productionDate === void 0 ? "Manuel adet kayd\u0131 ile do\u011Frulanan proses konumu; \xFCretim tarihi bilinmiyor." : "Manuel adet kayd\u0131 ile do\u011Frulanan proses konumu; ge\xE7mi\u015F tezgah i\u015Fi olu\u015Fturulmad\u0131." };
    if (op?.current || job.source === "current-turning" && process2 === "turning" || seed.processCurrentJobs?.some((current) => current.batchId === job.batchId && current.process === process2)) return { ...base, state: "running" };
    if (op) return { ...base, state: "scheduled" };
    let state = "capacity-blocked";
    let message = `${processLabel(process2)} i\xE7in tarih hesaplanamad\u0131; kapasite ve kay\u0131tl\u0131 yerle\u015Fimi kontrol edin.`;
    let code2 = state;
    if (lot?.stage === "on-hold" || lot?.stage === "unclassified") {
      code2 = lot.stage === "on-hold" ? "held" : "unclassified";
      state = "predecessor-pending";
      message = lot.stage === "on-hold" ? "Yar\u0131 mam\xFCl blokeli." : "Yar\u0131 mam\xFCl\xFCn ger\xE7ek konumu do\u011Frulanmal\u0131.";
    } else if (pause && route.indexOf(process2) >= route.indexOf(pause.process)) {
      state = process2 === pause.process ? "paused" : "predecessor-pending";
      code2 = state;
      message = process2 === pause.process ? "Ara verilen i\u015F kuyrukta korunuyor." : "Ara verilen \xF6nceki prosesin tamamlanmas\u0131 bekleniyor.";
    } else if (partial) {
      state = process2 === lot?.nextProcess ? "manual-required" : "predecessor-pending";
      code2 = state;
      message = state === "manual-required" ? "Yar\u0131m \xFCretim: bu prosesi Manuel \u015Farj ile kuyru\u011Fa ekleyin." : "\xD6nceki proses ve manuel \xFCretim onay\u0131 bekleniyor.";
    } else if (seed.plannedThroughProcess !== void 0 && productionProcessOrder(seed).indexOf(process2) > productionProcessOrder(seed).indexOf(seed.plannedThroughProcess)) {
      state = "predecessor-pending";
      code2 = state;
      message = `${processLabel(process2)} hen\xFCz planlanmad\u0131. Sonraki prosesi planla veya T\xFCm prosesi planla ile devam edin.`;
    } else if (warnings.some((w) => w.product === job.product && (w.code === "invalid-route" || w.code === "missing-parameter" && !w.batchId))) {
      state = "invalid-route";
      code2 = state;
      message = "\xDCr\xFCn rotas\u0131 veya proses parametreleri eksik.";
    } else if (route.indexOf(process2) > 0 && !job.operations.some((o) => (o.recordedProcess ?? o.process) === route[route.indexOf(process2) - 1])) {
      state = "predecessor-pending";
      code2 = state;
      message = "\xD6nceki prosesin haz\u0131r olma tarihi belirlenemedi.";
    }
    issues.push({ code: code2, message, process: process2 });
    return { ...base, state, reason: message };
  });
  if (!route.length) issues.push({ code: "invalid-route", message: "Aktif \xFCr\xFCn rotas\u0131 bulunamad\u0131." });
  if (!job.deliveryReadyAt && !issues.length) issues.push({ code: "missing-schedule", message: "Teslimata haz\u0131r tarih do\u011Frulanamad\u0131." });
  return { routeSteps, readinessIssues: issues };
}
function processQueueEntries(seed, jobs, operations) {
  const rows = /* @__PURE__ */ new Map();
  const intents = (seed.processOperationOverrides ?? []).filter((intent) => intent.routeMode !== "automatic");
  for (const pause of seed.productionInterruptions ?? []) {
    if (!isProductionInterruption(pause) || pause.completedAt || pause.process === "turning" || pause.process === "washing" || intents.some((i) => i.batchId === pause.chargeId && i.process === pause.process)) continue;
    intents.push({ batchId: pause.chargeId, process: pause.process, resourceId: pause.resourceId, requestedStart: pause.occurredAt, resumeAfterCurrent: true, updatedAt: "" });
  }
  for (const intent of intents) {
    const job = jobs.find((j) => j.batchId === intent.batchId);
    if (!job || job.quantity <= 0) continue;
    const step = job.routeSteps?.find((s) => s.process === intent.process);
    if (step?.state === "completed" || step?.state === "running") continue;
    if (seed.plannedThroughProcess !== void 0 && productionProcessOrder(seed).indexOf(intent.process) > productionProcessOrder(seed).indexOf(seed.plannedThroughProcess)) continue;
    if (seed.processCurrentJobs?.some((c) => c.batchId === job.batchId && c.process === intent.process)) continue;
    const op = operations.find((o) => o.batchId === job.batchId && o.process === intent.process && !o.actual && !o.current);
    rows.set(`${job.batchId}:${intent.process}`, { id: `${job.batchId}:${intent.process}`, batchId: job.batchId, product: job.product, workOrder: job.workOrder, quantity: job.quantity, process: intent.process, resourceId: intent.resourceId, scheduled: Boolean(op), operationId: op?.id, reason: op ? void 0 : step?.reason ?? "Kay\u0131tl\u0131 i\u015F i\xE7in tarih hesaplanamad\u0131; rota ve kapasiteyi kontrol edin.", queueOrder: intent.queueOrder ?? Number.MAX_SAFE_INTEGER, resumeAfterCurrent: Boolean(intent.resumeAfterCurrent) });
  }
  return [...rows.values()].sort((a, b) => Number(b.resumeAfterCurrent) - Number(a.resumeAfterCurrent) || a.queueOrder - b.queueOrder || a.id.localeCompare(b.id));
}

// lib/delivery-deduction.ts
function stablePart(value) {
  return value.replace(/[^a-zA-Z0-9_-]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 70);
}
function orderImportMetadataForSeed(seed) {
  if (seed.orderImport?.id && seed.orderImport.sourceFile && seed.orderImport.importedAt) return { ...seed.orderImport };
  const demand = seed.customerDemand;
  if (!demand?.sourceFile || !demand.importedAt) return null;
  return {
    id: `demand-${stablePart(demand.snapshotDate)}-${stablePart(demand.importedAt)}-${stablePart(demand.sourceFile)}`,
    sourceFile: demand.sourceFile,
    importedAt: demand.importedAt
  };
}
function effectiveDeliveryTimestamp(entry) {
  if (entry.deliveredAtPrecision === "day" && entry.deliveredAt) return entry.deliveredAt.slice(0, 10);
  if (entry.deliveredAtTime && Number.isFinite(Date.parse(entry.deliveredAtTime))) return new Date(entry.deliveredAtTime).toISOString();
  const deliveryDate = entry.deliveredAt?.slice(0, 10) ?? "";
  if (deliveryDate && entry.statusChangedAt && factoryDateInput(entry.statusChangedAt) === deliveryDate) {
    return new Date(entry.statusChangedAt).toISOString();
  }
  if (deliveryDate) return (/* @__PURE__ */ new Date(`${deliveryDate}T00:00:00+03:00`)).toISOString();
  return entry.statusChangedAt && Number.isFinite(Date.parse(entry.statusChangedAt)) ? new Date(entry.statusChangedAt).toISOString() : "";
}
function deliveryTimestampBounds(timestamp) {
  const dayOnly = /^\d{4}-\d{2}-\d{2}$/.test(timestamp);
  const lower = Date.parse(dayOnly ? `${timestamp}T00:00:00+03:00` : timestamp);
  return [lower, dayOnly ? lower + 864e5 - 1 : lower];
}
var uncertainCutoff = () => new Error("Teslim saati bilinmeyen g\xFCn kesim aral\u0131\u011F\u0131n\u0131n i\xE7inde b\xF6l\xFCn\xFCyor. Tam g\xFCn\xFC kapsayan tarih aral\u0131\u011F\u0131n\u0131 se\xE7in veya ger\xE7ek teslim saatini do\u011Frulay\u0131n.");
function deliveryAtOrBeforeCutoff(timestamp, cutoff) {
  const [lower, upper] = deliveryTimestampBounds(timestamp), boundary = Date.parse(cutoff);
  if (!Number.isFinite(boundary)) return false;
  if (lower <= boundary && upper > boundary) throw uncertainCutoff();
  return upper <= boundary;
}
function observationKey(row) {
  return JSON.stringify([
    row.id,
    row.cpm145hLineId,
    row.product,
    row.workOrder,
    row.completedQuantity,
    row.deliveredAt,
    row.cpm145hDocumentAt,
    row.wipAllocations,
    row.statusChangedAt
  ]);
}
function deliveryObservations(seed) {
  const bounds = {};
  const rows = seed.productionHistory ?? [];
  const counts = /* @__PURE__ */ new Map();
  for (const row of rows) {
    if (row.cpm145hLineId) counts.set(row.cpm145hLineId, (counts.get(row.cpm145hLineId) ?? 0) + 1);
  }
  const moves = (seed.wipMovements ?? []).filter((m) => m.kind === "delivered" && m.occurredAtPrecision === "day");
  for (const row of rows) {
    const day = row.deliveredAt;
    const allocation = row.wipAllocations?.[0];
    const recorded = row.statusChangedAt;
    if (row.inventoryStatus !== "delivered" || row.deliveredAtPrecision !== "day" || row.deliveredAtTime || !day || day !== row.cpm145hDocumentAt || !row.cpm145hLineId || counts.get(row.cpm145hLineId) !== 1 || row.statusChangeReason !== "145H Ambar Teslimat tamamland\u0131 (CPM)" || !allocation || row.wipAllocations?.length !== 1 || allocation.quantity !== row.completedQuantity || !recorded || !/(?:Z|[+-]\d{2}:\d{2})$/.test(recorded) || !Number.isFinite(Date.parse(recorded)) || factoryDateInput(recorded) !== day) continue;
    const matches = moves.filter((m) => m.lotId === allocation.lotId && m.recordedAt === recorded);
    const move = matches[0];
    if (matches.length === 1 && move.quantity === allocation.quantity && move.note === row.statusChangeReason && Math.floor(move.occurredAt) === factoryNowSerial(day + "T00:00:00+03:00")) {
      bounds[observationKey(row)] = recorded;
    }
  }
  return bounds;
}
function planTimestamp(entry, filter) {
  if (filter.observedBy && entry.deliveredAt && !entry.deliveredAtPrecision && (!Number.isFinite(Date.parse(entry.deliveredAtTime ?? "")) || !entry.cpm145hLineId && entry.statusChangeReason?.startsWith("145H Ambar Teslimat tamamland\u0131"))) {
    return entry.deliveredAt.slice(0, 10);
  }
  return effectiveDeliveryTimestamp(entry);
}
function windowMembership(entry, timestamp, filter) {
  const [value, upper] = deliveryTimestampBounds(timestamp);
  const start = Date.parse(filter.startAt), end = Date.parse(filter.endAt);
  if (![value, start, end].every(Number.isFinite)) return false;
  const proof = value !== upper && filter.observedBy?.[observationKey(entry)];
  const observed = proof ? Date.parse(proof) : NaN;
  const latest = observed >= value && observed <= upper && observed <= end ? observed : upper;
  if (latest < start || latest === start && !filter.includeStart || value > end) return false;
  if ((filter.includeStart ? value >= start : value > start) && latest <= end) return true;
  return null;
}
function choiceKey(entry, source, filter) {
  return JSON.stringify([
    source.id,
    source.importedAt,
    source.shipmentsThrough,
    filter.startAt,
    filter.includeStart,
    entry.id,
    entry.product,
    entry.workOrder,
    entry.completedQuantity,
    effectiveDeliveryTimestamp(entry)
  ]);
}
function validateFilter(filter) {
  const start = Date.parse(filter.startAt);
  const end = Date.parse(filter.endAt);
  if (!Number.isFinite(start) || !Number.isFinite(end)) throw new Error("Teslimat ba\u015Flang\u0131\xE7 veya plan \xE7al\u0131\u015Fma zaman\u0131 ge\xE7ersiz.");
  if (start > end) throw new Error("Teslimat ba\u015Flang\u0131\xE7 zaman\u0131 plan\u0131n \xE7al\u0131\u015Fma zaman\u0131ndan sonra olamaz.");
}
function deductDeliveries(input, comparisonOnly = false) {
  validateFilter(input.filter);
  if (input.filter.enabled && input.orderImport.shipmentsThrough && (Date.parse(input.filter.startAt) < Date.parse(input.orderImport.shipmentsThrough) || Date.parse(input.filter.startAt) === Date.parse(input.orderImport.shipmentsThrough) && input.filter.includeStart)) throw new Error("Bu tarihe kadar teslimatlar g\xFCnl\xFCk Excel bakiyesinden d\xFC\u015F\xFCld\xFC. Teslimat ba\u015Flang\u0131c\u0131n\u0131 dosya kesiminden sonra se\xE7in.");
  const orders = input.orders.map((order) => ({ ...order, deliveryMilestones: order.deliveryMilestones?.map((milestone) => ({ ...milestone })) }));
  const grossDemand = orders.reduce((sum, order) => sum + Math.max(0, order.quantity), 0);
  const importedProducts = new Set([...input.importProducts].map((product) => product.trim().toUpperCase()).filter(Boolean));
  const orderIndexesByProduct = /* @__PURE__ */ new Map();
  orders.forEach((order, index) => {
    const code2 = order.product.trim().toUpperCase();
    orderIndexesByProduct.set(code2, [...orderIndexesByProduct.get(code2) ?? [], index]);
  });
  for (const indexes of orderIndexesByProduct.values()) {
    indexes.sort((left, right) => orders[left].dueDate.localeCompare(orders[right].dueDate) || orders[left].sourceRow - orders[right].sourceRow);
  }
  const remainingByOrder = orders.map((order) => Math.max(0, order.quantity));
  const deductedByOrder = orders.map(() => 0);
  const seenIds = /* @__PURE__ */ new Set();
  const candidates = input.filter.enabled ? (input.productionHistory ?? []).filter((entry) => entry.inventoryStatus === "delivered" && entry.completedQuantity > 0 && !seenIds.has(entry.id) && seenIds.add(entry.id)).map((entry) => ({ entry, deliveredAt: planTimestamp(entry, input.filter) })).filter(({ entry, deliveredAt }) => {
    if (!deliveredAt) return false;
    const inside = windowMembership(entry, deliveredAt, input.filter);
    if (inside !== null) return inside;
    if (comparisonOnly) return true;
    const choice = input.filter.dayChoices?.[choiceKey(entry, input.orderImport, input.filter)];
    if (choice !== "include" && choice !== "exclude") {
      throw new Error("Teslim saati bilinmeyen her kay\u0131t i\xE7in Dahil et veya Hari\xE7 tut se\xE7in.");
    }
    return choice === "include";
  }).sort((left, right) => left.deliveredAt.localeCompare(right.deliveredAt) || left.entry.id.localeCompare(right.entry.id)) : [];
  const items = [];
  for (const { entry, deliveredAt } of candidates) {
    const product = entry.product.trim().toUpperCase();
    const indexes = orderIndexesByProduct.get(product) ?? [];
    if (!importedProducts.has(product)) {
      items.push({ entryId: entry.id, sourceEntryId: entry.sourceEntryId, product, workOrder: entry.workOrder, deliveredAt, quantity: entry.completedQuantity, deductedQuantity: 0, excessQuantity: 0, matchedOrderIds: [], status: "unmatched" });
      continue;
    }
    if (!indexes.length) {
      items.push({ entryId: entry.id, sourceEntryId: entry.sourceEntryId, product, workOrder: entry.workOrder, deliveredAt, quantity: entry.completedQuantity, deductedQuantity: 0, excessQuantity: 0, matchedOrderIds: [], status: "outside-scope" });
      continue;
    }
    let remainingDelivery = entry.completedQuantity;
    let deductedQuantity2 = 0;
    const matchedOrderIds = [];
    for (const index of indexes) {
      if (remainingDelivery <= 0) break;
      const deducted = Math.min(remainingDelivery, remainingByOrder[index]);
      if (deducted <= 0) continue;
      remainingByOrder[index] -= deducted;
      deductedByOrder[index] += deducted;
      remainingDelivery -= deducted;
      deductedQuantity2 += deducted;
      matchedOrderIds.push(orders[index].id);
    }
    items.push({
      entryId: entry.id,
      sourceEntryId: entry.sourceEntryId,
      product,
      workOrder: entry.workOrder,
      deliveredAt,
      quantity: entry.completedQuantity,
      deductedQuantity: deductedQuantity2,
      excessQuantity: remainingDelivery,
      matchedOrderIds,
      status: remainingDelivery > 0 ? "excess" : "matched"
    });
  }
  const adjustedOrders = orders.flatMap((order, index) => {
    const deduction = deductedByOrder[index];
    const quantity2 = Math.max(0, order.quantity - deduction);
    if (quantity2 <= 0) return [];
    const milestones = orderDeliveryMilestones(order).map((milestone) => ({ ...milestone, quantity: Math.max(0, milestone.quantity - deduction) })).filter((milestone) => milestone.quantity > 0 && milestone.quantity < quantity2);
    return [{
      ...order,
      quantity: quantity2,
      allowPartial: milestones.length > 0,
      partialDeliveryQuantity: milestones[0]?.quantity ?? 0,
      partialDeliveryDate: milestones[0]?.date ?? "",
      deliveryMilestones: milestones
    }];
  });
  const deductedQuantity = deductedByOrder.reduce((sum, quantity2) => sum + quantity2, 0);
  const excessDeliveryQuantity = items.reduce((sum, item) => sum + item.excessQuantity, 0);
  const snapshot = {
    import: { ...input.orderImport },
    filter: { ...input.filter },
    grossDemand,
    deductedQuantity,
    plannedDemand: Math.max(0, grossDemand - deductedQuantity),
    excessDeliveryQuantity,
    items
  };
  const products = [...new Set(orders.map((order) => order.product.trim().toUpperCase()))].map((product) => {
    const indexes = orderIndexesByProduct.get(product) ?? [];
    const productGross = indexes.reduce((sum, index) => sum + orders[index].quantity, 0);
    const productDeducted = indexes.reduce((sum, index) => sum + deductedByOrder[index], 0);
    return {
      product,
      orderIds: indexes.map((index) => orders[index].id),
      grossDemand: productGross,
      deductedQuantity: productDeducted,
      plannedDemand: Math.max(0, productGross - productDeducted),
      excessDeliveryQuantity: items.filter((item) => item.product === product).reduce((sum, item) => sum + item.excessQuantity, 0)
    };
  });
  return {
    adjustedOrders,
    snapshot,
    products,
    unmatchedItems: items.filter((item) => item.status === "unmatched")
  };
}
function calculateDeliveryDeduction(input) {
  const importProducts = [...input.importProducts];
  const selected = deductDeliveries({ ...input, importProducts });
  const coverageStart = input.orderImport.shipmentsThrough ?? input.orderImport.importedAt;
  const importedAt = Date.parse(coverageStart);
  if (!Number.isFinite(importedAt)) throw new Error("Excel y\xFCkleme zaman\u0131 ge\xE7ersiz; teslimat kapsam\u0131 do\u011Frulanamad\u0131.");
  const earlierStart = input.filter.enabled && Date.parse(input.filter.startAt) < importedAt;
  const inclusive = deductDeliveries({ ...input, importProducts, filter: {
    ...input.filter,
    enabled: true,
    startAt: earlierStart ? input.filter.startAt : coverageStart,
    includeStart: earlierStart ? input.filter.includeStart : !input.orderImport.shipmentsThrough
  } }, true);
  const selectedIds = new Set(selected.snapshot.items.map((item) => item.entryId));
  return {
    ...selected,
    excludedItems: inclusive.snapshot.items.filter((item) => !selectedIds.has(item.entryId) && item.matchedOrderIds.length > 0),
    includingExcludedProducts: inclusive.products
  };
}

// lib/process-planning.ts
var TOP_DEMAND_WIP_PRODUCT_LIMIT = 5;
function rankedDemandProductMap(seed, limit = Number.POSITIVE_INFINITY) {
  const totals = /* @__PURE__ */ new Map();
  for (const order of seed.orders ?? []) {
    if (!Number.isFinite(order.quantity) || order.quantity <= 0) continue;
    const code2 = order.product.trim().toUpperCase();
    if (!code2) continue;
    const existing = totals.get(code2) ?? { demand: 0, dueDate: "9999" };
    existing.demand += order.quantity;
    if (order.dueDate && order.dueDate < existing.dueDate) existing.dueDate = order.dueDate;
    totals.set(code2, existing);
  }
  const ranked = [...totals.entries()].sort((left, right) => right[1].demand - left[1].demand || left[1].dueDate.localeCompare(right[1].dueDate) || left[0].localeCompare(right[0])).slice(0, Number.isFinite(limit) ? Math.max(0, limit) : void 0);
  return new Map(ranked.map(([code2, info], rank) => [code2, { rank, demand: info.demand, topTier: rank < TOP_DEMAND_WIP_PRODUCT_LIMIT }]));
}
function openingStockEntryProcess(area, groupId, route) {
  if (groupId === "warehouse") return void 0;
  const pick = (candidates) => candidates.find((candidate) => route.includes(candidate));
  if (area === "cubuk-filtre") {
    if (groupId === "form-front") return pick(["form-grinding", "diameter-grinding", "gtm", "measuring", "milling", "final-inspection", "filter-visual"]);
    if (groupId === "mill-front") return pick(["milling", "measuring", "final-inspection", "filter-visual"]);
    if (groupId === "visual-front") return pick(["filter-visual", "final-inspection"]);
    return void 0;
  }
  if (groupId === "turning-end") return pick(["drilling", "deburring", "gkm"]);
  if (groupId === "drilling-end") return pick(["deburring", "gkm"]);
  if (groupId === "visual-front") return pick(["gkm"]);
  return void 0;
}
function splitOpeningStockQuantities(quantity2, batchSize) {
  if (!Number.isSafeInteger(quantity2) || quantity2 <= 0) return [];
  if (!Number.isSafeInteger(batchSize) || batchSize <= 0 || quantity2 <= batchSize) return [quantity2];
  const parts = [];
  let remaining = quantity2;
  while (remaining > 0) {
    const chunk = Math.min(batchSize, remaining);
    parts.push(chunk);
    remaining -= chunk;
  }
  return parts;
}
function sourceSharedCharge(source) {
  return source.batch?.sharedCharge ?? source.machine?.currentJob.sharedCharge ?? source.lot?.sharedCharge;
}
function sourceChargeKey(source) {
  return `${source.product}:${sourceSharedCharge(source)?.id ?? (source.workOrder.trim() || source.id)}`;
}
function calculateDownstreamSetup(process2, previous, next, settings) {
  if (settings?.enabled && (process2 === "drilling" || process2 === "deburring" || process2 === "gkm")) {
    const values = settings.setupMinutes[process2];
    const key = !previous ? "first" : previous.product === next.product ? "sameProduct" : previous.family !== next.family ? "differentFamily" : previous.setupKey === next.setupKey ? "sameKey" : "differentKey";
    return { hours: values[key] / 60, label: "SETUP S\xFCreleri" };
  }
  if (process2 === "gkm") return { hours: 0, label: "GKM ge\xE7i\u015Fi \xB7 setup yok" };
  if (!previous) return process2 === "drilling" ? { hours: 3, label: "\u0130lk delme haz\u0131rl\u0131\u011F\u0131" } : { hours: 1, label: "\u0130lk \xE7apak alma haz\u0131rl\u0131\u011F\u0131" };
  if (previous.product === next.product) return { hours: 0, label: "Ayn\u0131 \xFCr\xFCn \xB7 setup yok" };
  if (process2 === "deburring") return { hours: 1, label: "\xDCr\xFCn de\u011Fi\u015Fimi" };
  if (previous.family !== next.family) return { hours: 5, label: "Piston \u2194 Center Pin ge\xE7i\u015Fi" };
  if (previous.setupKey === next.setupKey) return { hours: 1, label: "Ayn\u0131 delik \xE7ap\u0131" };
  return { hours: 3, label: "Farkl\u0131 delik \xE7ap\u0131" };
}
function addProcessWaitWorkdays(seed, startValue, workdaysValue) {
  return addFactoryWorkdays(seed, startValue, workdaysValue);
}
function validateProcessMasterData(master) {
  const warnings = [];
  const resources = /* @__PURE__ */ new Map();
  for (const resource of master.resources) {
    if (resources.has(resource.id)) warnings.push({ code: "duplicate-definition", message: `${resource.id} i\u015F merkezi birden fazla tan\u0131mlanm\u0131\u015F.` });
    resources.set(resource.id, resource);
  }
  const products = /* @__PURE__ */ new Set();
  for (const product of master.products) {
    if (products.has(product.product)) warnings.push({ code: "duplicate-definition", product: product.product, message: `${product.product} \xFCr\xFCn rotas\u0131 birden fazla tan\u0131mlanm\u0131\u015F.` });
    products.add(product.product);
    const expected = product.route ? product.route.filter((process2) => process2 !== "turning") : product.family === "piston" ? ["drilling", "deburring", "gkm"] : ["drilling", "gkm"];
    if (product.route && (!product.route.length || product.route.join("|") !== (product.family === "cubuk-filtre" ? FILTER_PROCESS_ORDER : PRODUCT_PROCESS_ORDER).filter((process2) => product.route.includes(process2)).join("|"))) warnings.push({ code: "invalid-route", product: product.product, message: `${product.product} aktif proses s\u0131ras\u0131 ge\xE7ersiz.` });
    const actual = product.processes.slice().sort((left, right) => left.sequence - right.sequence).map((item) => item.process);
    if (actual.join("|") !== expected.join("|")) warnings.push({ code: "invalid-route", product: product.product, message: `${product.product} rotas\u0131 beklenen proses s\u0131ras\u0131yla uyu\u015Fmuyor.` });
    const processKeys = /* @__PURE__ */ new Set();
    for (const parameter of product.processes) {
      if (processKeys.has(parameter.process)) warnings.push({ code: "duplicate-definition", product: product.product, message: `${product.product} i\xE7in ${parameter.process} prosesi birden fazla tan\u0131mlanm\u0131\u015F.` });
      processKeys.add(parameter.process);
      if (parameter.process === "drilling" && !parameter.setupKey.trim()) warnings.push({ code: "missing-parameter", product: product.product, message: `${product.product} i\xE7in matkap \xE7ap\u0131 tan\u0131ml\u0131 de\u011Fil.` });
      for (const resourceId of parameter.resourcePriority) {
        const resource = resources.get(resourceId);
        if (!resource || resource.process !== parameter.process) {
          warnings.push({ code: "missing-resource", product: product.product, message: `${product.product} \xB7 ${parameter.process} i\xE7in ${resourceId} i\u015F merkezi bulunamad\u0131.` });
        }
        const capacity = parameter.unitsPerShift[resourceId];
        if (!Number.isFinite(capacity) || capacity <= 0) warnings.push({ code: "invalid-capacity", product: product.product, message: `${product.product} \xB7 ${resourceId} vardiya kapasitesi ge\xE7ersiz.` });
      }
    }
  }
  return warnings;
}
function turningOperation(seed, source) {
  const { batch, masterProduct } = source;
  const machine = source.machine ?? seed.machines.find((item) => item.id === batch?.machineId);
  if (!machine) throw new Error("Torna kayna\u011F\u0131 bulunamad\u0131.");
  const current = source.source === "current-turning" ? machine.currentJob : void 0;
  const start = current?.start ?? batch?.start ?? 0;
  const end = current?.end ?? batch?.end ?? 0;
  const quantity2 = current?.quantity ?? batch?.quantity ?? source.quantity;
  const product = current?.product ?? batch?.product ?? source.product;
  const diameter = current?.diameter ?? batch?.diameter ?? "";
  return {
    id: `${source.id}:turning`,
    ...sourceSharedCharge(source) ? { sharedCharge: sourceSharedCharge(source) } : {},
    batchId: source.id,
    product,
    family: masterProduct.family,
    quantity: quantity2,
    process: "turning",
    sequence: 0,
    resourceId: machine.id,
    resourceName: machine.name,
    setupKey: diameter,
    unitsPerShift: machine.rates[product.toUpperCase()] ?? 0,
    setupHours: batch?.setupHours ?? 0,
    runHours: batch?.runHours ?? Math.max(0, (end - start) * 24),
    waitWorkdaysBefore: 0,
    readyAt: start,
    start,
    end,
    source: source.source,
    actual: false,
    workOrder: source.workOrder
  };
}
function actualWipOperations(lot, masterProduct) {
  if (!lot) return [];
  return (lot.completedSteps ?? []).map((step, index) => ({
    id: `${lot.id}:${step.process}:actual:${index}`,
    batchId: lot.id,
    product: lot.product,
    family: masterProduct?.family ?? lot.family,
    quantity: step.quantity,
    process: step.process === "washing" ? "gkm" : step.process,
    recordedProcess: step.process,
    sequence: step.process === "turning" ? 0 : masterProduct?.processes.find((item) => item.process === step.process)?.sequence ?? index + 1,
    resourceId: step.resourceId,
    resourceName: step.resourceName,
    setupKey: "actual",
    unitsPerShift: 0,
    setupHours: 0,
    runHours: step.startPrecision === "day" || step.endPrecision === "day" ? 0 : Math.max(0, (step.end - step.start) * 24),
    actualDurationUnknown: step.startPrecision === "day" || step.endPrecision === "day",
    startPrecision: step.startPrecision,
    endPrecision: step.endPrecision,
    waitWorkdaysBefore: 0,
    waitRuleLabel: "Fiili kay\u0131t \xB7 kay\u0131tl\u0131 ba\u015Flang\u0131\xE7 ve biti\u015F",
    readyAt: step.start,
    start: step.start,
    end: step.end,
    plannedStart: step.plannedStart,
    plannedEnd: step.plannedEnd,
    source: "wip",
    actual: true,
    workOrder: lot.workOrder,
    wipLotId: lot.id
  }));
}
function processCalendarSeed(seed, resourceId) {
  if (!resourceId.startsWith("B-01-S")) return seed;
  const shared = (seed.calendarEvents ?? []).filter((event) => event.machineId === "B-01");
  if (!shared.length) return seed;
  return {
    ...seed,
    calendarEvents: [
      ...seed.calendarEvents ?? [],
      ...shared.map((event) => ({ ...event, id: `${event.id}-${resourceId}`, machineId: resourceId }))
    ]
  };
}
function processResource(master, resourceId) {
  return master.resources.find((resource) => resource.id === resourceId);
}
function setupSourceForOperation(operation) {
  return {
    product: operation.product,
    family: operation.family,
    setupKey: operation.setupKey
  };
}
function findPlacement(seed, batchId, product, process2, allowInheritance, byBatch) {
  if (!seed.processOperationOverrides?.length || byBatch?.size === 0) return void 0;
  const machine = seed.machines?.find((item) => `current:${item.id}` === batchId);
  for (const id of processPlacementIdentities(seed, batchId, allowInheritance)) {
    const rows = byBatch ? byBatch.get(id) : seed.processOperationOverrides;
    const match = rows?.find((item) => item.batchId === id && item.process === process2 && (!item.sourceProduct || item.sourceProduct === product) && (!item.sourceCurrentJobKey || machine && currentJobRouteIdentity(machine) === item.sourceCurrentJobKey));
    if (match) return match;
  }
}
var inputDateSerial2 = (value) => value ? (Date.parse(`${value}T00:00:00Z`) - Date.UTC(1899, 11, 30)) / 864e5 : 0;
function wipPlanStartFloor(seed) {
  const createdAt = seed.activePlanRun?.createdAt;
  if (!createdAt) return 0;
  const planDay = inputDateSerial2(factoryDateInput(createdAt));
  if (!Number.isFinite(planDay) || planDay <= 0) return 0;
  const scopeEnd = inputDateSerial2(seed.activePlanRun?.scope?.endDate ?? "");
  const effectiveEnd = Math.max(
    scopeEnd,
    ...(seed.machines ?? []).filter((machine) => machine.active && Number.isFinite(machine.planEnd)).map((machine) => machine.planEnd)
  );
  if (effectiveEnd > 0 && planDay > effectiveEnd) return 0;
  return planDay;
}
function assignSourceDueDates(seed, sources) {
  const scopeEndSerial = inputDateSerial2(seed.activePlanRun?.scope?.endDate ?? "");
  const standardGoal = seed.activePlanRun?.optimizationGoal === "standard" && scopeEndSerial > 0;
  const byProduct = /* @__PURE__ */ new Map();
  const scopeLastSerialByProduct = /* @__PURE__ */ new Map();
  const sortedOrders = [...seed.orders ?? []].filter((order) => Number.isFinite(order.quantity) && order.quantity > 0).sort((left, right) => (left.dueDate || "9999").localeCompare(right.dueDate || "9999") || left.id.localeCompare(right.id));
  for (const order of sortedOrders) {
    const code2 = order.product.trim().toUpperCase();
    const list = byProduct.get(code2) ?? [];
    const prior = list.at(-1)?.quantity ?? 0;
    const milestones = orderDeliveryMilestones(order).filter((milestone) => milestone.quantity > 0 && milestone.date);
    const hasMilestones = milestones.length > 0;
    const rawMilestones = [
      ...milestones,
      ...order.dueDate ? [{ id: "final", quantity: order.quantity, date: order.dueDate }] : []
    ].sort((left, right) => left.date.localeCompare(right.date) || left.quantity - right.quantity);
    const scopeLastDate = standardGoal ? rawMilestones.filter((milestone) => {
      const serial2 = inputDateSerial2(milestone.date);
      return serial2 > 0 && serial2 <= scopeEndSerial;
    }).at(-1)?.date : void 0;
    if (hasMilestones && scopeLastDate) scopeLastSerialByProduct.set(code2, inputDateSerial2(scopeLastDate));
    for (const milestone of rawMilestones) {
      const rawSerial = inputDateSerial2(milestone.date);
      const effectiveDate = scopeLastDate && rawSerial > 0 && rawSerial <= scopeEndSerial ? scopeLastDate : milestone.date;
      const dueSerial = inputDateSerial2(effectiveDate);
      const cumulativeQuantity = prior + milestone.quantity;
      if (dueSerial > 0 && cumulativeQuantity > (list.at(-1)?.quantity ?? 0)) {
        list.push({ quantity: cumulativeQuantity, dueSerial, date: effectiveDate });
      }
    }
    byProduct.set(code2, list);
  }
  const cumulativeByProduct = /* @__PURE__ */ new Map();
  const cutoff = seed.customerDemand?.snapshotDate ? inputDateSerial2(seed.customerDemand.snapshotDate) : Number.NaN;
  if (Number.isFinite(cutoff)) {
    const deductedIds = new Set(
      (seed.activePlanRun?.deliveryDeduction?.items ?? []).flatMap(
        (item) => item.sourceEntryId ? [item.entryId, item.sourceEntryId] : [item.entryId]
      )
    );
    const seen = /* @__PURE__ */ new Set();
    for (const entry of seed.productionHistory ?? []) {
      if (entry.inventoryStatus !== "delivered" || entry.completedQuantity <= 0 || seen.has(entry.id) || deductedIds.has(entry.id)) continue;
      seen.add(entry.id);
      const ts = effectiveDeliveryTimestamp(entry);
      if (!ts) continue;
      const dateStr = /^\d{4}-\d{2}-\d{2}$/.test(ts.trim()) ? ts.trim() : factoryDateInput(ts);
      const deliveredSerial = inputDateSerial2(dateStr);
      if (Number.isFinite(deliveredSerial) && deliveredSerial >= cutoff) {
        const code2 = entry.product.trim().toUpperCase();
        cumulativeByProduct.set(code2, (cumulativeByProduct.get(code2) ?? 0) + Math.max(0, Math.trunc(entry.completedQuantity)));
      }
    }
  }
  for (const source of sources) {
    const code2 = source.product.trim().toUpperCase();
    const checkpoints = byProduct.get(code2) ?? [];
    const prior = cumulativeByProduct.get(code2) ?? 0;
    cumulativeByProduct.set(code2, prior + source.quantity);
    const checkpoint = checkpoints.find((item) => item.quantity > prior) ?? checkpoints.at(-1);
    const own = source.batch?.demandDueDate ? inputDateSerial2(source.batch.demandDueDate) : 0;
    if (own <= 0) {
      source.dueSerial = checkpoint?.dueSerial;
    } else if (source.batch?.pullForward && checkpoint && checkpoint.dueSerial < own) {
      source.dueSerial = checkpoint.dueSerial;
    } else if (standardGoal && source.batch?.demandCheckpointId === "order-total" && checkpoint && own === scopeLastSerialByProduct.get(code2) && checkpoint.dueSerial > own) {
      source.dueSerial = checkpoint.dueSerial;
    } else {
      source.dueSerial = own;
    }
  }
}
function sourceDueSerial(seed, source) {
  if (source.dueSerial !== void 0) return source.dueSerial;
  const own = source.batch?.demandDueDate ? inputDateSerial2(source.batch.demandDueDate) : 0;
  if (own > 0) return own;
  const dates = seed.orders.filter((order) => order.product.toUpperCase() === source.product.toUpperCase() && order.quantity > 0 && order.dueDate).map((order) => inputDateSerial2(order.dueDate)).filter((value) => value > 0);
  return dates.length ? Math.min(...dates) : void 0;
}
function estimateDeliveryReadyFromStage(seed, master, source, stage) {
  const route = productProcessRoute(source.masterProduct);
  const stageIndex = route.indexOf(stage.process);
  if (stageIndex < 0) return Number.POSITIVE_INFINITY;
  let previous = stage;
  const shiftHours = getSetupSettings(seed).shiftHours;
  for (const process2 of route.slice(stageIndex + 1)) {
    if (process2 === "turning") continue;
    const parameter = source.masterProduct.processes.find((item) => item.process === process2);
    if (!parameter) return Number.POSITIVE_INFINITY;
    const rule = flowRule(seed, source.masterProduct.family, previous.process, process2);
    let best;
    try {
      const readyAt = rule?.mode === "static" ? addDepartmentWorkMinutes(seed, previous.end, rule.minutes) : rule?.mode === "dynamic" && !parameter.leadStages?.length ? previous.start : applyProcessLeadStages(
        seed,
        addProcessWaitWorkdays(seed, previous.end, processWaitWorkdays(seed, previous.process)),
        parameter.leadStages
      );
      for (const resourceId of activeProcessResourceIds(parameter)) {
        const resource = processResource(master, resourceId);
        const rate = parameter.unitsPerShift[resourceId];
        if (!resource?.active || resource.process !== process2 || resource.defaultShifts <= 0 || !resourceSupportsProcessProduct(resource, source.masterProduct) || !Number.isFinite(rate) || rate <= 0) continue;
        const setupHours = parameter.setupMinutesByResource ? (parameter.setupMinutesByResource[resourceId] + (parameter.handlingMinutes ?? 0)) / 60 : calculateDownstreamSetup(process2, void 0, { product: source.product, family: source.masterProduct.family, setupKey: parameter.setupKey }, seed.flowSettings).hours;
        if (!Number.isFinite(setupHours)) continue;
        const runHours = source.quantity / rate * shiftHours;
        const startAt = Math.max(readyAt, resource.availableStart ?? readyAt);
        const calendar = processCalendarSeed(seed, resourceId);
        try {
          const timing = rule?.mode === "dynamic" ? dynamicFlowTiming(seed, calendar, resource, { ...previous, source: source.source, quantity: source.quantity, actual: false }, startAt, setupHours, runHours, source.quantity, rule.minutes) : addMachineCapacityHours(calendar, { id: resourceId, shiftFactor: resource.defaultShifts, finishOffset: 0 }, startAt, setupHours + runHours);
          if (resource.planEnd && timing.end > Math.floor(resource.planEnd) + 1 + 1e-8) continue;
          if (!best || timing.end < best.end) best = { process: process2, resourceId, setupHours, start: timing.start, end: timing.end };
        } catch {
        }
      }
    } catch {
      return Number.POSITIVE_INFINITY;
    }
    if (!best) return Number.POSITIVE_INFINITY;
    previous = best;
  }
  try {
    return routedDeliveryReadyAt(seed, previous.end, source.masterProduct.family, previous.process);
  } catch {
    return Number.POSITIVE_INFINITY;
  }
}
function downstreamSetupRank(process2, option, queue, nextSetup, pinnedForResource, firstSetupHours) {
  const previous = option.gapIndex >= 0 ? option.previousOperation ? setupSourceForOperation(option.previousOperation) : void 0 : queue;
  if (previous?.product === nextSetup.product || Boolean(pinnedForResource?.has(nextSetup.product))) return 0;
  if (process2 === "drilling" && previous) {
    if (previous.family !== nextSetup.family && option.setupHours > firstSetupHours + 1e-8) return 3;
    if (previous.setupKey === nextSetup.setupKey && option.setupHours < firstSetupHours - 1e-8) return 1;
  }
  return 2;
}
function scheduleStage(seed, master, process2, sources, operationsByKey, warnings, includeInterruptedCandidates = false) {
  const isPistonDownstream = seed.productionArea !== "cubuk-filtre" && (process2 === "drilling" || process2 === "deburring" || process2 === "gkm");
  const queueByResource = /* @__PURE__ */ new Map();
  const eligibleResources = /* @__PURE__ */ new Map();
  const usableResources = (source, parameter) => {
    let ids = eligibleResources.get(source.masterProduct);
    if (!ids) {
      ids = activeProcessResourceIds(parameter).filter((id) => {
        const resource = processResource(master, id);
        return resource?.active && resource.process === process2 && resource.defaultShifts > 0 && resourceSupportsProcessProduct(resource, source.masterProduct) && Number.isFinite(parameter.unitsPerShift[id]) && parameter.unitsPerShift[id] > 0;
      });
      eligibleResources.set(source.masterProduct, ids);
    }
    return ids;
  };
  const overridesByBatch = /* @__PURE__ */ new Map();
  for (const row of seed.processOperationOverrides ?? []) {
    if (row.process !== process2) continue;
    const rows = overridesByBatch.get(row.batchId);
    if (rows) rows.push(row);
    else overridesByBatch.set(row.batchId, [row]);
  }
  const overrideCache = /* @__PURE__ */ new Map();
  const placementOverride = (batchId, product, allowInheritance = true) => {
    if (!overridesByBatch.size) return void 0;
    const key = JSON.stringify([batchId, product, allowInheritance]);
    if (!overrideCache.has(key)) overrideCache.set(key, findPlacement(seed, batchId, product, process2, allowInheritance, overridesByBatch));
    return overrideCache.get(key);
  };
  const machineFreeTimes = /* @__PURE__ */ new Map();
  const machineFree = (item) => {
    let free = machineFreeTimes.get(item.source);
    if (free === void 0) {
      free = process2 === "drilling" || isPistonDownstream ? Math.min(...usableResources(item.source, item.parameter).map((id) => Math.max(
        processResource(master, id)?.availableStart ?? 0,
        ...seed.productionArea === "cubuk-filtre" ? [] : (seed.processCurrentJobs ?? []).filter((job) => job.resourceId === id && job.batchId !== item.source.id).map((job) => job.end)
      )), Number.POSITIVE_INFINITY) : 0;
      machineFreeTimes.set(item.source, free);
    }
    return free;
  };
  const strategy = master.planningStrategies?.[process2] ?? (process2 === "drilling" ? "campaign" : "earliest-ready");
  const rankedDemand = rankedDemandProductMap(seed);
  const topDemandCompare = (leftProduct, rightProduct) => {
    const leftEntry = rankedDemand.get(leftProduct.trim().toUpperCase());
    const rightEntry = rankedDemand.get(rightProduct.trim().toUpperCase());
    const leftTop = Boolean(leftEntry?.topTier);
    const rightTop = Boolean(rightEntry?.topTier);
    if (leftTop !== rightTop) return leftTop ? -1 : 1;
    if (Boolean(leftEntry) !== Boolean(rightEntry)) return leftEntry ? -1 : 1;
    if (leftEntry && rightEntry && leftEntry.demand !== rightEntry.demand) return rightEntry.demand - leftEntry.demand;
    return 0;
  };
  const candidates = sources.flatMap((source) => {
    if (!source.nextProcess) return [];
    const stages = productionProcessOrder(seed);
    if (seed.plannedThroughProcess !== void 0 && stages.indexOf(process2) > stages.indexOf(seed.plannedThroughProcess) && !seed.processCurrentJobs?.some((item) => item.batchId === source.id && item.process === process2)) return [];
    const parameter = source.masterProduct.processes.find((item) => item.process === process2);
    if (!parameter) return [];
    if (source.masterProduct.route && !source.masterProduct.route.includes(process2)) return [];
    const orderedRoute = productProcessRoute(source.masterProduct).filter((item) => item !== "turning").map((process3) => ({ process: process3 }));
    const routeIndex = orderedRoute.findIndex((item) => item.process === process2);
    const nextRouteIndex = orderedRoute.findIndex((item) => item.process === source.nextProcess);
    if (nextRouteIndex < 0) return [];
    if (routeIndex < nextRouteIndex) return [];
    const predecessorProcess = routeIndex > 0 ? orderedRoute[routeIndex - 1].process : "turning";
    const predecessor = operationsByKey.get(`${source.id}:${predecessorProcess}`);
    const firstRemaining = process2 === source.nextProcess;
    const interrupted = activeLotInterruptions(seed, source.lot).length > 0;
    const explicitPlacement = overridesByBatch.get(source.id)?.some((item) => item.routeMode !== "automatic");
    const running = seed.processCurrentJobs?.some((item) => item.batchId === source.id && item.process === process2);
    if (seed.productionInterruptions?.some((item) => isProductionInterruption(item) && !item.completedAt && item.chargeId === source.id && item.process === source.nextProcess) && !firstRemaining) return [];
    if (interrupted && !running && !explicitPlacement && !(includeInterruptedCandidates && firstRemaining)) return [];
    if (!predecessor && !firstRemaining) {
      warnings.push({ code: "missing-parameter", product: source.product, batchId: source.id, message: `${source.product} \xB7 ${process2} i\xE7in \xF6nceki rota ad\u0131m\u0131 bulunamad\u0131.` });
      return [];
    }
    const effectiveWaitWorkdays = seed.productionArea === "cubuk-filtre" ? firstRemaining && source.source === "wip" ? 0 : parameter.waitWorkdaysBefore : firstRemaining && source.source === "wip" ? 0 : processWaitWorkdays(seed, predecessorProcess);
    const filterGap = seed.productionArea === "cubuk-filtre" ? parameter.finishGapMinutes : void 0;
    const rule = typeof filterGap === "number" && Number.isFinite(filterGap) && filterGap >= 0 ? { mode: "dynamic", minutes: filterGap } : flowRule(seed, source.masterProduct.family, predecessorProcess, process2);
    let legacyReadyAt;
    try {
      legacyReadyAt = applyProcessLeadStages(seed, firstRemaining ? source.source === "wip" ? source.releaseAt : addProcessWaitWorkdays(seed, predecessor?.end ?? source.releaseAt, effectiveWaitWorkdays) : addProcessWaitWorkdays(seed, predecessor.end, effectiveWaitWorkdays), firstRemaining && source.source === "wip" ? [] : parameter.leadStages);
    } catch (error) {
      warnings.push({ code: "invalid-capacity", product: source.product, batchId: source.id, message: error instanceof Error ? error.message : "Bekleme takvimi hesaplanamad\u0131." });
      return [];
    }
    const wipFloor = wipPlanStartFloor(seed);
    const usesRule = rule && !(firstRemaining && source.source === "wip");
    const dynamicHasSupplyCurve = Boolean(
      predecessor && !predecessor.current && !(predecessor.process === "turning" && predecessor.source === "current-turning") && !predecessor.actual && predecessor.quantity === source.quantity
    );
    const readyAt = usesRule ? rule.mode === "static" ? addDepartmentWorkMinutes(seed, predecessor?.end ?? source.releaseAt, rule.minutes) : parameter.leadStages?.length ? legacyReadyAt : dynamicHasSupplyCurve ? predecessor.start : predecessor?.end ?? source.releaseAt : legacyReadyAt;
    const storedOverride = placementOverride(source.id, source.product, !interrupted);
    const currentJob = seed.processCurrentJobs?.find((item) => item.batchId === source.id && item.process === process2);
    const scheduleReadyAt = !currentJob && firstRemaining && (!storedOverride || storedOverride.routeMode === "automatic" || storedOverride.routeMode === "priority") ? Math.max(readyAt, wipFloor) : readyAt;
    const override = storedOverride?.routeMode === "automatic" && !storedOverride.parallelAllocations ? void 0 : storedOverride?.routeMode === "priority" ? { ...storedOverride, requestedStart: scheduleReadyAt } : storedOverride;
    const hours = (minutes) => String(Math.round(minutes / 60 * 100) / 100).replace(".", ",");
    const waitRuleLabel = currentJob ? "\xC7al\u0131\u015Fan i\u015F \xB7 kay\u0131tl\u0131 ba\u015Flang\u0131\xE7" : firstRemaining && source.source === "wip" ? "Kay\u0131tl\u0131 haz\u0131r olma (yar\u0131 mamul)" : usesRule ? rule.mode === "dynamic" ? `Biti\u015F fark\u0131 hedefi ${hours(rule.minutes)} takvim saati` : `${hours(rule.minutes)} \xE7al\u0131\u015Fma saati` : effectiveWaitWorkdays > 0 ? `${effectiveWaitWorkdays} i\u015F g\xFCn\xFC` : "Bekleme yok";
    return [{ source, parameter, predecessor, readyAt, scheduleReadyAt, override, currentJob, effectiveWaitWorkdays, waitRuleLabel, rule: usesRule ? rule : void 0 }];
  }).sort((left, right) => {
    if (Boolean(left.currentJob) !== Boolean(right.currentJob)) return left.currentJob ? -1 : 1;
    if (Boolean(left.override?.resumeAfterCurrent) !== Boolean(right.override?.resumeAfterCurrent)) return left.override?.resumeAfterCurrent ? -1 : 1;
    const leftOrder = left.override?.queueOrder ?? Number.MAX_SAFE_INTEGER;
    const rightOrder = right.override?.queueOrder ?? Number.MAX_SAFE_INTEGER;
    if (leftOrder !== rightOrder) return leftOrder - rightOrder;
    const leftScheduleAt = Math.max(left.scheduleReadyAt, left.override?.requestedStart ?? left.scheduleReadyAt, Number.isFinite(machineFree(left)) ? machineFree(left) : 0);
    const rightScheduleAt = Math.max(right.scheduleReadyAt, right.override?.requestedStart ?? right.scheduleReadyAt, Number.isFinite(machineFree(right)) ? machineFree(right) : 0);
    if (Math.abs(leftScheduleAt - rightScheduleAt) > 1e-8) return leftScheduleAt - rightScheduleAt;
    if (process2 === "drilling") {
      const difference = usableResources(left.source, left.parameter).length - usableResources(right.source, right.parameter).length;
      if (difference) return difference;
    }
    const rank = (source) => source === "wip" ? 0 : source === "current-turning" ? 1 : 2;
    const eitherWip = left.source.source === "wip" || right.source.source === "wip";
    if (!isPistonDownstream) {
      if (left.source.source !== right.source.source) return rank(left.source.source) - rank(right.source.source);
      if (eitherWip) {
        const demandOrder = topDemandCompare(left.source.product, right.source.product);
        if (demandOrder) return demandOrder;
      }
    }
    if (isPistonDownstream) {
      if (Boolean(left.override) !== Boolean(right.override)) return left.override ? -1 : 1;
      const leftDue = sourceDueSerial(seed, left.source) ?? Number.MAX_SAFE_INTEGER;
      const rightDue = sourceDueSerial(seed, right.source) ?? Number.MAX_SAFE_INTEGER;
      if (leftDue !== rightDue) return leftDue - rightDue;
      if (eitherWip) {
        const demandOrder = topDemandCompare(left.source.product, right.source.product);
        if (demandOrder) return demandOrder;
      }
      if (process2 === "drilling") {
        const feeds = (item) => productProcessRoute(item.source.masterProduct).includes("deburring") ? 0 : 1;
        if (feeds(left) !== feeds(right)) return feeds(left) - feeds(right);
      }
      if (left.source.source !== right.source.source) return rank(left.source.source) - rank(right.source.source);
    }
    if (strategy === "campaign") {
      const setupOrder = left.parameter.setupKey.localeCompare(right.parameter.setupKey, "tr", { numeric: true });
      if (setupOrder) return setupOrder;
      const productOrder = left.source.product.localeCompare(right.source.product, "tr", { numeric: true });
      if (productOrder) return productOrder;
    }
    return left.readyAt - right.readyAt || left.source.releaseAt - right.source.releaseAt || left.source.id.localeCompare(right.source.id);
  });
  const pinnedProducts = /* @__PURE__ */ new Map();
  for (const item of candidates) if (item.override && !item.currentJob) {
    const set = pinnedProducts.get(item.override.resourceId) ?? /* @__PURE__ */ new Set();
    set.add(item.source.product);
    pinnedProducts.set(item.override.resourceId, set);
  }
  const scheduled = [];
  const formResources = /* @__PURE__ */ new Map();
  if (seed.productionArea === "cubuk-filtre" && process2 === "form-grinding") for (const source of sources) {
    const step = source.lot?.completedSteps.find((item) => item.process === "form-grinding");
    if (step && !formResources.has(sourceChargeKey(source))) formResources.set(sourceChargeKey(source), step.resourceId);
  }
  const singleMachineResources = /* @__PURE__ */ new Map();
  const canUseSingleMachineResource = (source, parameter, resourceId) => {
    if (!usableResources(source, parameter).includes(resourceId)) return false;
    if (seed.productionArea === "cubuk-filtre" && !Number.isFinite(parameter.setupMinutesByResource?.[resourceId])) return false;
    return true;
  };
  if (seed.productionArea === "cubuk-filtre" && FILTER_SINGLE_MACHINE_PROCESSES.has(process2)) {
    const productKey = (product) => product.trim().toUpperCase();
    for (const item of candidates) {
      if (!item.currentJob) continue;
      const key = productKey(item.source.product);
      if (!singleMachineResources.has(key) && canUseSingleMachineResource(item.source, item.parameter, item.currentJob.resourceId)) {
        singleMachineResources.set(key, item.currentJob.resourceId);
      }
    }
    for (const job of seed.processCurrentJobs ?? []) {
      if (job.process !== process2) continue;
      const key = productKey(job.product);
      if (singleMachineResources.has(key)) continue;
      const masterProduct = processMasterDataForProduct(master, job.product);
      const parameter = masterProduct?.processes.find((entry) => entry.process === process2);
      const resource = processResource(master, job.resourceId);
      if (masterProduct && parameter && resource?.active && resource.process === process2 && resource.defaultShifts > 0 && resourceSupportsProcessProduct(resource, masterProduct) && activeProcessResourceIds(parameter).includes(job.resourceId) && Number.isFinite(parameter.unitsPerShift[job.resourceId]) && parameter.unitsPerShift[job.resourceId] > 0 && Number.isFinite(parameter.setupMinutesByResource?.[job.resourceId])) {
        singleMachineResources.set(key, job.resourceId);
      }
    }
    for (const source of sources) {
      const step = source.lot?.completedSteps.find((entry) => entry.process === process2);
      if (!step) continue;
      const key = productKey(source.product);
      if (singleMachineResources.has(key)) continue;
      const parameter = source.masterProduct.processes.find((entry) => entry.process === process2);
      if (parameter && canUseSingleMachineResource(source, parameter, step.resourceId)) {
        singleMachineResources.set(key, step.resourceId);
      }
    }
    for (const item of candidates) {
      if (item.currentJob || !item.override || item.override.parallelAllocations) continue;
      const key = productKey(item.source.product);
      if (!singleMachineResources.has(key) && canUseSingleMachineResource(item.source, item.parameter, item.override.resourceId)) {
        singleMachineResources.set(key, item.override.resourceId);
      }
    }
  }
  const pending = [...candidates];
  const lastOpByResource = /* @__PURE__ */ new Map();
  let consecutiveProduct;
  let ranOrderedParallel = false;
  while (pending.length) {
    if (!ranOrderedParallel && !pending[0].currentJob && isFilterParallelProcess(seed, process2) && pending.some((cand) => !cand.currentJob && cand.override?.parallelAllocations?.some((part) => part.queueOrder !== void 0))) {
      ranOrderedParallel = true;
      const orderedParallel = [];
      for (let i = pending.length - 1; i >= 0; i -= 1) {
        const cand = pending[i];
        if (!cand.currentJob && cand.override?.parallelAllocations?.some((part) => part.queueOrder !== void 0)) {
          orderedParallel.push(pending.splice(i, 1)[0]);
        }
      }
      orderedParallel.reverse();
      const shiftHours = getSetupSettings(seed).shiftHours;
      const partsByResource = /* @__PURE__ */ new Map();
      const placedByCandidate = /* @__PURE__ */ new Map();
      const failedCandidates = /* @__PURE__ */ new Set();
      for (const cand of orderedParallel) {
        const parts = cand.override.parallelAllocations;
        if (!parts.length || new Set(parts.map((part) => part.id)).size !== parts.length) {
          failedCandidates.add(cand);
          continue;
        }
        for (const part of parts) {
          if (!Number.isSafeInteger(part.quantity) || part.quantity <= 0 || !Number.isFinite(part.requestedStart)) {
            failedCandidates.add(cand);
            continue;
          }
          partsByResource.set(part.resourceId, [...partsByResource.get(part.resourceId) ?? [], { cand, part }]);
        }
      }
      for (const [resourceId, entries] of partsByResource) {
        const resource = processResource(master, resourceId);
        entries.sort(
          (left, right) => (left.part.queueOrder ?? Number.MAX_SAFE_INTEGER) - (right.part.queueOrder ?? Number.MAX_SAFE_INTEGER) || left.part.requestedStart - right.part.requestedStart || left.part.id.localeCompare(right.part.id)
        );
        for (const { cand, part } of entries) {
          if (failedCandidates.has(cand)) continue;
          const { source: source2, parameter: parameter2, predecessor: predecessor2, readyAt: readyAt2, scheduleReadyAt: scheduleReadyAt2, override: override2, effectiveWaitWorkdays: effectiveWaitWorkdays2, waitRuleLabel: waitRuleLabel2 } = cand;
          const activeResources2 = activeProcessResourceIds(parameter2);
          const unitsPerShift = parameter2.unitsPerShift[resourceId];
          if (!resource || resource.process !== process2 || !resource.active || resource.defaultShifts <= 0 || !resourceSupportsProcessProduct(resource, source2.masterProduct) || !activeResources2.includes(resourceId) || !Number.isFinite(unitsPerShift) || unitsPerShift <= 0 || seed.productionArea === "cubuk-filtre" && !Number.isFinite(parameter2.setupMinutesByResource?.[resourceId])) {
            failedCandidates.add(cand);
            continue;
          }
          const nextSetup2 = { product: source2.product, family: source2.masterProduct.family, setupKey: parameter2.setupKey };
          const queue = queueByResource.get(resourceId);
          const setup = parameter2.setupMinutesByResource ? { hours: ((queue?.product === source2.product ? 0 : parameter2.setupMinutesByResource[resourceId]) + (parameter2.handlingMinutes ?? 0)) / 60, label: "Operasyon rotas\u0131 haz\u0131rl\u0131\u011F\u0131" } : calculateDownstreamSetup(process2, queue, nextSetup2, seed.productionArea === "cubuk-filtre" ? void 0 : seed.flowSettings);
          if (!Number.isFinite(setup.hours)) {
            failedCandidates.add(cand);
            continue;
          }
          const predecessorAnchor = process2 === "filter-visual" ? scheduleReadyAt2 : predecessor2?.end ?? scheduleReadyAt2;
          const partFloor = override2?.routeMode === "priority" || override2?.routeMode === "automatic" ? scheduleReadyAt2 : part.requestedStart;
          const start = Math.max(scheduleReadyAt2, predecessorAnchor, partFloor, queue?.tail ?? scheduleReadyAt2, resource.availableStart ?? 0);
          const runHours = part.quantity / unitsPerShift * shiftHours;
          const calendar = processCalendarSeed(seed, resourceId);
          const machine = { id: resourceId, shiftFactor: resource.defaultShifts, finishOffset: 0 };
          let timing = addMachineCapacityHours(calendar, machine, start, setup.hours + runHours);
          if (process2 === "filter-visual" && predecessor2 && timing.end < predecessor2.end - 1e-8) {
            const shiftedStart = Math.max(start, predecessor2.end - (timing.end - timing.start));
            timing = addMachineCapacityHours(calendar, machine, shiftedStart, setup.hours + runHours);
          }
          if (resource.planEnd && timing.end > Math.floor(resource.planEnd) + 1 + 1e-8) {
            failedCandidates.add(cand);
            continue;
          }
          if (override2?.routeMode === "keep" && (Math.abs(timing.start - part.requestedStart) > 1e-6 || part.preservedEnd !== void 0 && Math.abs(timing.end - part.preservedEnd) > 1e-6)) {
            failedCandidates.add(cand);
            continue;
          }
          const sharedCharge = sourceSharedCharge(source2) ?? { id: source2.id, quantity: source2.quantity };
          const portion = {
            sharedCharge,
            parallelPortion: true,
            id: part.id,
            batchId: source2.id,
            product: source2.product,
            family: source2.masterProduct.family,
            quantity: part.quantity,
            process: process2,
            sequence: parameter2.sequence,
            resourceId: resource.id,
            resourceName: resource.name,
            setupKey: parameter2.setupKey,
            unitsPerShift,
            setupHours: setup.hours,
            runHours,
            waitWorkdaysBefore: effectiveWaitWorkdays2,
            waitRuleLabel: waitRuleLabel2,
            readyAt: process2 === "filter-visual" ? readyAt2 : Math.max(readyAt2, predecessor2?.end ?? readyAt2),
            start: timing.start,
            end: timing.end,
            predecessorOperationId: predecessor2?.id,
            requiresInterruptionConfirmation: activeLotInterruptions(seed, source2.lot).length > 0,
            manualCandidate: false,
            source: source2.source,
            actual: false,
            current: false,
            workOrder: source2.workOrder,
            wipLotId: source2.lot?.id,
            manualOverride: Boolean(override2)
          };
          placedByCandidate.set(cand, [...placedByCandidate.get(cand) ?? [], portion]);
          queueByResource.set(resourceId, { tail: timing.end, ...nextSetup2 });
          lastOpByResource.set(resourceId, portion);
        }
      }
      for (const cand of orderedParallel) {
        const placed = placedByCandidate.get(cand) ?? [];
        const expectedParts = cand.override.parallelAllocations;
        if (failedCandidates.has(cand) || placed.length !== expectedParts.length || placed.reduce((sum, part) => sum + part.quantity, 0) !== cand.source.quantity) {
          warnings.push({ code: "placement-conflict", product: cand.source.product, batchId: cand.source.id, message: `${cand.source.product} \xB7 ${processLabelForError(process2)} ortak \u015Farj paylar\u0131 miktar veya kapasite ile uyu\u015Fmuyor. \xDCretim ak\u0131\u015F\u0131n\u0131 d\xFCzenle ile yeniden inceleyin.` });
          continue;
        }
        for (const portion of placed) scheduled.push(portion);
        const firstPart = placed[0];
        operationsByKey.set(`${cand.source.id}:${process2}`, {
          ...firstPart,
          id: `${cand.source.id}:${process2}`,
          resourceId: "",
          quantity: cand.source.quantity,
          start: Math.min(...placed.map((part) => part.start)),
          end: Math.max(...placed.map((part) => part.end))
        });
      }
      if (!pending.length) break;
    }
    let index = 0;
    let continuationResource;
    const first = pending[0];
    if (seed.productionArea === "cubuk-filtre" && !first.currentJob && !first.override) {
      const earliestTail = (cand) => {
        let best = Infinity;
        for (const id of usableResources(cand.source, cand.parameter)) {
          const tail = Math.max(queueByResource.get(id)?.tail ?? cand.scheduleReadyAt, processResource(master, id)?.availableStart ?? 0);
          if (tail < best) best = tail;
        }
        return best;
      };
      const freeAt = Math.min(...usableResources(first.source, first.parameter).map((id) => Math.max(first.scheduleReadyAt, queueByResource.get(id)?.tail ?? first.scheduleReadyAt, processResource(master, id)?.availableStart ?? 0)));
      const activeKeys = process2 === "gtm" ? new Set(scheduled.filter((operation2) => operation2.start <= freeAt && operation2.end > freeAt).map((operation2) => `${operation2.product}:${operation2.sharedCharge?.id ?? (operation2.workOrder.trim() || operation2.batchId)}`)) : /* @__PURE__ */ new Set();
      let avoidActiveGtm = false;
      if (process2 === "gtm" && activeKeys.has(sourceChargeKey(first.source))) {
        const different = pending.findIndex((item2) => !item2.currentJob && !item2.override && item2.scheduleReadyAt <= freeAt && !activeKeys.has(sourceChargeKey(item2.source)) && usableResources(item2.source, item2.parameter).some((id) => Math.max(queueByResource.get(id)?.tail ?? item2.scheduleReadyAt, processResource(master, id)?.availableStart ?? 0) <= freeAt));
        if (different >= 0) {
          index = different;
          avoidActiveGtm = true;
        }
      }
      if (!consecutiveProduct) {
        const sibIdx = pending.findIndex((item2) => {
          if (item2.currentJob || item2.override || item2.scheduleReadyAt > freeAt + 1e-8) return false;
          const sharedId = sourceSharedCharge(item2.source)?.id;
          const wo = item2.source.workOrder.trim();
          if (!sharedId || !wo) return false;
          if (process2 === "gtm" && activeKeys.has(sourceChargeKey(item2.source))) return false;
          const matchResource = usableResources(item2.source, item2.parameter).find((id) => {
            const prevOp = lastOpByResource.get(id);
            if (!prevOp || prevOp.actual || prevOp.current || prevOp.parallelPortion) return false;
            if (prevOp.sharedCharge?.id !== sharedId || prevOp.workOrder.trim() !== wo) return false;
            const avail = Math.max(prevOp.end, processResource(master, id)?.availableStart ?? 0);
            return avail <= freeAt + 1e-8 && item2.scheduleReadyAt <= prevOp.end + 1e-8 && earliestTail(item2) <= freeAt + 1e-8;
          });
          if (matchResource) {
            continuationResource = matchResource;
            return true;
          }
          return false;
        });
        if (sibIdx >= 0 && (!avoidActiveGtm || !activeKeys.has(sourceChargeKey(pending[sibIdx].source)))) {
          index = sibIdx;
        } else {
          continuationResource = void 0;
        }
      }
    }
    if (isPistonDownstream && !first.currentJob && !first.override) {
      const firstUsable = usableResources(first.source, first.parameter);
      if (firstUsable.length > 0) {
        const freeAt = Math.min(...firstUsable.map((id) => Math.max(first.scheduleReadyAt, queueByResource.get(id)?.tail ?? first.scheduleReadyAt, processResource(master, id)?.availableStart ?? 0)));
        const shiftHours = getSetupSettings(seed).shiftHours;
        const readySetupRank = (candidate) => {
          const setup = { product: candidate.source.product, family: candidate.source.masterProduct.family, setupKey: candidate.parameter.setupKey };
          const firstSetupHours = calculateDownstreamSetup(process2, void 0, setup, seed.flowSettings).hours;
          let best = 4;
          for (const id of usableResources(candidate.source, candidate.parameter)) {
            const tail = Math.max(queueByResource.get(id)?.tail ?? 0, processResource(master, id)?.availableStart ?? 0);
            if (tail > freeAt + 1e-8) continue;
            const queue = queueByResource.get(id);
            const hours = calculateDownstreamSetup(process2, queue, setup, seed.flowSettings).hours;
            const rank = downstreamSetupRank(process2, { gapIndex: -1, setupHours: hours }, queue, setup, pinnedProducts.get(id), firstSetupHours);
            if (rank < best) best = rank;
          }
          return best;
        };
        const earliestFeasibleStart = (candidate) => {
          const setup = { product: candidate.source.product, family: candidate.source.masterProduct.family, setupKey: candidate.parameter.setupKey };
          let bestStart = Number.POSITIVE_INFINITY;
          for (const id of usableResources(candidate.source, candidate.parameter)) {
            const res = processResource(master, id);
            const rate = candidate.parameter.unitsPerShift[id];
            if (!res || !Number.isFinite(rate) || rate <= 0) continue;
            const queue = queueByResource.get(id);
            const reqStart = Math.max(candidate.scheduleReadyAt, queue?.tail ?? candidate.scheduleReadyAt, res.availableStart ?? candidate.scheduleReadyAt);
            if (candidate.rule?.mode === "dynamic" && candidate.predecessor) {
              const setupH = calculateDownstreamSetup(process2, queue, setup, seed.flowSettings).hours;
              const runH = candidate.source.quantity / rate * shiftHours;
              try {
                const start = dynamicFlowTiming(seed, processCalendarSeed(seed, id), res, candidate.predecessor, reqStart, setupH, runH, candidate.source.quantity, candidate.rule.minutes).start;
                if (start < bestStart) bestStart = start;
              } catch {
              }
            } else if (reqStart < bestStart) {
              bestStart = reqStart;
            }
          }
          return bestStart;
        };
        const readyIndices = [];
        for (let i = 0; i < pending.length; i += 1) {
          const candidate = pending[i];
          if (candidate.currentJob || candidate.override) break;
          if (candidate.scheduleReadyAt <= freeAt + 1e-8) readyIndices.push(i);
        }
        if (readyIndices.length > 1) {
          const startCache = /* @__PURE__ */ new Map();
          const startOf = (idx) => {
            let value = startCache.get(idx);
            if (value === void 0) {
              value = earliestFeasibleStart(pending[idx]);
              startCache.set(idx, value);
            }
            return value;
          };
          const minActualStart = Math.min(...readyIndices.map(startOf));
          readyIndices.sort((a, b) => {
            const left = pending[a], right = pending[b];
            const leftStart = startOf(a), rightStart = startOf(b);
            const leftImmediate = leftStart <= minActualStart + 1e-6;
            const rightImmediate = rightStart <= minActualStart + 1e-6;
            if (leftImmediate !== rightImmediate) return leftImmediate ? -1 : 1;
            if (!leftImmediate && Math.abs(leftStart - rightStart) > 1e-6) return leftStart - rightStart;
            if (process2 === "drilling") {
              const leftConstrained = usableResources(left.source, left.parameter).length === 1;
              const rightConstrained = usableResources(right.source, right.parameter).length === 1;
              if (leftConstrained !== rightConstrained) return leftConstrained ? -1 : 1;
            }
            const leftDue = sourceDueSerial(seed, left.source) ?? Number.MAX_SAFE_INTEGER;
            const rightDue = sourceDueSerial(seed, right.source) ?? Number.MAX_SAFE_INTEGER;
            if (leftDue !== rightDue) return leftDue - rightDue;
            const leftRank = readySetupRank(left);
            const rightRank = readySetupRank(right);
            if (leftRank === 0 !== (rightRank === 0)) return leftRank === 0 ? -1 : 1;
            if (left.source.source === "wip" || right.source.source === "wip") {
              const demandOrder = topDemandCompare(left.source.product, right.source.product);
              if (demandOrder) return demandOrder;
            }
            if (leftDue < Number.MAX_SAFE_INTEGER || strategy === "campaign") {
              const setupDiff = leftRank - rightRank;
              if (setupDiff) return setupDiff;
            }
            return a - b;
          });
          index = readyIndices[0];
        }
      }
    }
    if (consecutiveProduct && !first.currentJob && !first.override && !pending[index].override && !pending[index].currentJob) {
      const next = pending.findIndex((row) => row.source.product === consecutiveProduct && !row.currentJob && !row.override);
      if (next >= 0) index = next;
    }
    const [item] = pending.splice(index, 1);
    const { source, parameter, predecessor, readyAt, scheduleReadyAt, override, currentJob, effectiveWaitWorkdays, waitRuleLabel, rule } = item;
    const nextSetup = { product: source.product, family: source.masterProduct.family, setupKey: parameter.setupKey };
    const activeResources = activeProcessResourceIds(parameter);
    const consolidatedResource = process2 === "milling" ? sourceSharedCharge(source)?.consolidated?.milling : void 0;
    const sameFormResource = !override && seed.productionArea === "cubuk-filtre" && process2 === "form-grinding" ? formResources.get(sourceChargeKey(source)) : void 0;
    const singleMachine = requiresFilterSingleMachine(seed, source.product, process2);
    consecutiveProduct = singleMachine && !override && !currentJob && (process2 === "gtm" || process2 === "form-grinding") ? source.product : void 0;
    const singleProductKey = source.product.trim().toUpperCase();
    const pinnedProductResource = singleMachine && !currentJob && !override ? singleMachineResources.get(singleProductKey) : void 0;
    const baseResourceCandidates = currentJob ? [currentJob.resourceId] : (override && !override.parallelAllocations ? activeResources.filter((id) => id === override.resourceId) : activeResources).filter((id) => (!sameFormResource || id === sameFormResource) && (!consolidatedResource || id === consolidatedResource));
    const preferredCandidates = pinnedProductResource && !sameFormResource && baseResourceCandidates.includes(pinnedProductResource) ? [pinnedProductResource] : continuationResource && !sameFormResource && baseResourceCandidates.includes(continuationResource) ? [continuationResource] : baseResourceCandidates;
    const evaluateCandidates = (candidateIds) => candidateIds.flatMap((resourceId, priority) => {
      const resource = processResource(master, resourceId);
      const unitsPerShift = parameter.unitsPerShift[resourceId];
      if (!resource || resource.process !== process2 || !resource.active || resource.defaultShifts <= 0 || !resourceSupportsProcessProduct(resource, source.masterProduct) || !Number.isFinite(unitsPerShift) || unitsPerShift <= 0) return [];
      if (!currentJob && seed.productionArea === "cubuk-filtre" && !Number.isFinite(parameter.setupMinutesByResource?.[resourceId])) return [];
      const queue = queueByResource.get(resourceId);
      const setup = parameter.setupMinutesByResource ? { hours: ((queue?.product === source.product ? 0 : parameter.setupMinutesByResource[resourceId]) + (parameter.handlingMinutes ?? 0)) / 60, label: "Operasyon rotas\u0131 haz\u0131rl\u0131\u011F\u0131" } : calculateDownstreamSetup(process2, queue, nextSetup, seed.productionArea === "cubuk-filtre" ? void 0 : seed.flowSettings);
      if (!Number.isFinite(setup.hours)) return [];
      const runHours = currentJob ? Math.max(0, (currentJob.end - currentJob.start) * 24 - currentJob.setupHours) : source.quantity / unitsPerShift * getSetupSettings(seed).shiftHours;
      const requestedStart = Math.max(scheduleReadyAt, queue?.tail ?? scheduleReadyAt, override?.requestedStart ?? scheduleReadyAt, currentJob ? readyAt : resource.availableStart ?? scheduleReadyAt);
      const timeline = currentJob ? { start: currentJob.start, end: currentJob.end } : rule?.mode === "dynamic" && predecessor ? dynamicFlowTiming(seed, processCalendarSeed(seed, resource.id), resource, predecessor, requestedStart, setup.hours, runHours, source.quantity, rule.minutes) : addMachineCapacityHours(
        processCalendarSeed(seed, resource.id),
        { id: resource.id, shiftFactor: resource.defaultShifts, finishOffset: 0 },
        requestedStart,
        setup.hours + runHours
      );
      const options = [{ resource, unitsPerShift, setupHours: setup.hours, protectedSetupHoursAfter: 0, runHours, priority, gapIndex: -1, previousOperation: void 0, ...timeline }].filter((option) => currentJob || isFilterParallelProcess(seed, process2) && !singleMachine && (!override || override.parallelAllocations) || !resource.planEnd || option.end <= Math.floor(resource.planEnd) + 1 + 1e-8);
      if (!currentJob && process2 === "drilling") {
        const reservations = scheduled.filter((operation2) => operation2.resourceId === resource.id).sort((left, right) => left.start - right.start || left.end - right.end || left.id.localeCompare(right.id));
        const currentEnd = Math.max(0, ...reservations.filter((operation2) => operation2.current).map((operation2) => operation2.end));
        const gaps = reservations.map((nextReservation, index2) => ({
          nextReservation,
          previousOperation: reservations[index2 - 1],
          cursor: Math.max(reservations[index2 - 1]?.end ?? 0, currentEnd),
          tail: reservations[index2 - 1] ? setupSourceForOperation(reservations[index2 - 1]) : void 0
        }));
        const calendarSeed = processCalendarSeed(seed, resource.id);
        for (const [gapIndex, gap] of gaps.entries()) {
          const nextOverride = placementOverride(gap.nextReservation.batchId, gap.nextReservation.product);
          if (override?.queueOrder !== void 0 && nextOverride?.queueOrder !== void 0 && override.queueOrder > nextOverride.queueOrder) continue;
          const incomingSetup = calculateDownstreamSetup(process2, gap.tail, nextSetup, seed.productionArea === "cubuk-filtre" ? void 0 : seed.flowSettings);
          const gapStart = Math.max(scheduleReadyAt, gap.cursor, override?.requestedStart ?? scheduleReadyAt, resource.availableStart ?? scheduleReadyAt);
          if (gapStart > gap.nextReservation.start + 2e-6 + 1e-8) continue;
          const gapTimeline = rule?.mode === "dynamic" && predecessor ? dynamicFlowTiming(seed, calendarSeed, resource, predecessor, gapStart, incomingSetup.hours, runHours, source.quantity, rule.minutes) : addMachineCapacityHours(
            calendarSeed,
            { id: resource.id, shiftFactor: resource.defaultShifts, finishOffset: 0 },
            gapStart,
            incomingSetup.hours + runHours
          );
          if (resource.planEnd && gapTimeline.end > Math.floor(resource.planEnd) + 1 + 1e-8) continue;
          const requiredReservedSetup = calculateDownstreamSetup(process2, nextSetup, setupSourceForOperation(gap.nextReservation), seed.productionArea === "cubuk-filtre" ? void 0 : seed.flowSettings).hours;
          const protectedSetupHoursAfter = Math.max(0, requiredReservedSetup - gap.nextReservation.setupHours);
          const restored = addMachineCapacityHours(
            calendarSeed,
            { id: resource.id, shiftFactor: resource.defaultShifts, finishOffset: 0 },
            gapTimeline.end,
            protectedSetupHoursAfter
          );
          if (restored.end > gap.nextReservation.start + 1e-8) continue;
          options.push({
            resource,
            unitsPerShift,
            setupHours: incomingSetup.hours,
            protectedSetupHoursAfter,
            runHours,
            priority,
            gapIndex,
            previousOperation: gap.previousOperation,
            ...gapTimeline
          });
        }
      }
      return options;
    }).sort((left, right) => left.end - right.end || left.priority - right.priority || left.resource.id.localeCompare(right.resource.id));
    let evaluated = evaluateCandidates(preferredCandidates);
    if (!evaluated.length && pinnedProductResource && preferredCandidates.length === 1 && baseResourceCandidates.length > 1) {
      evaluated = evaluateCandidates(baseResourceCandidates);
    }
    if (singleMachine && !currentJob && !override && !pinnedProductResource && !sameFormResource && evaluated.length > 1) {
      const remainingItems = pending.filter((other) => !other.currentJob && other.source.product.trim().toUpperCase() === singleProductKey);
      if (remainingItems.length > 0) {
        const shiftHours = getSetupSettings(seed).shiftHours;
        const handlingHours = (parameter.handlingMinutes ?? 0) / 60;
        const sortedRemaining = [...remainingItems].sort((a, b) => a.scheduleReadyAt - b.scheduleReadyAt);
        const fittingAll = evaluated.filter((option) => {
          const resource = option.resource;
          if (!resource.planEnd) return true;
          const horizon = Math.floor(resource.planEnd) + 1 + 1e-8;
          let cursor = option.end;
          for (const rem of sortedRemaining) {
            const remStart = Math.max(cursor, rem.scheduleReadyAt, resource.availableStart ?? rem.scheduleReadyAt);
            const remRunHours = rem.source.quantity / option.unitsPerShift * shiftHours;
            const remTimeline = addMachineCapacityHours(
              processCalendarSeed(seed, resource.id),
              { id: resource.id, shiftFactor: resource.defaultShifts, finishOffset: 0 },
              remStart,
              handlingHours + remRunHours
            );
            cursor = remTimeline.end;
            if (cursor > horizon) return false;
          }
          return true;
        });
        if (fittingAll.length > 0) evaluated = fittingAll;
      }
    }
    const uniqueParallelOptions = isFilterParallelProcess(seed, process2) ? [...new Map(evaluated.map((option) => [option.resource.id, option])).values()] : [];
    let parallel = isFilterParallelProcess(seed, process2) && !singleMachine && !currentJob && !override && !consolidatedResource && uniqueParallelOptions.length > 1 ? allocateSharedQuantity(source.quantity, uniqueParallelOptions.map((option) => {
      const predecessorAnchor = process2 === "filter-visual" ? scheduleReadyAt : predecessor?.end ?? scheduleReadyAt;
      const start = Math.max(scheduleReadyAt, predecessorAnchor, queueByResource.get(option.resource.id)?.tail ?? scheduleReadyAt, option.resource.availableStart ?? scheduleReadyAt);
      const end = option.resource.planEnd ? Math.floor(option.resource.planEnd) + 1 - 1e-6 : start + 366;
      const hoursPerPiece = getSetupSettings(seed).shiftHours / option.unitsPerShift;
      const calendar = processCalendarSeed(seed, option.resource.id);
      const machine = { id: option.resource.id, shiftFactor: option.resource.defaultShifts, finishOffset: 0 };
      return {
        resource: option,
        start,
        end,
        setupHours: option.setupHours,
        capacity: (until) => Math.max(0, machineCapacityHoursBetween(calendar, machine, start, until) - option.setupHours) / hoursPerPiece,
        timing: (quantity2) => {
          const raw = addMachineCapacityHours(calendar, machine, start, option.setupHours + quantity2 * hoursPerPiece);
          if (process2 === "filter-visual" && predecessor && raw.end < predecessor.end - 1e-8) {
            const shiftedStart = Math.max(start, predecessor.end - (raw.end - raw.start));
            return addMachineCapacityHours(calendar, machine, shiftedStart, option.setupHours + quantity2 * hoursPerPiece);
          }
          return raw;
        }
      };
    }), { mode: "balanced", step: 1e3, maxFinishSpreadHours: 3, allowSubset: true }) : void 0;
    if (isFilterParallelProcess(seed, process2) && !currentJob && override?.parallelAllocations) {
      const parts = override.parallelAllocations;
      const tails = /* @__PURE__ */ new Map();
      const placed = parts.flatMap((part) => {
        if (!Number.isSafeInteger(part.quantity) || part.quantity <= 0 || !Number.isFinite(part.requestedStart)) return [];
        const automatic = override.routeMode === "automatic";
        const options = evaluated.filter((item2) => automatic || item2.resource.id === part.resourceId).flatMap((option) => {
          const resourceId = option.resource.id;
          const start = Math.max(scheduleReadyAt, predecessor?.end ?? scheduleReadyAt, automatic ? scheduleReadyAt : part.requestedStart, queueByResource.get(resourceId)?.tail ?? scheduleReadyAt, tails.get(resourceId) ?? 0, option.resource.availableStart ?? 0);
          const timing = addMachineCapacityHours(
            processCalendarSeed(seed, resourceId),
            { id: resourceId, shiftFactor: option.resource.defaultShifts, finishOffset: 0 },
            start,
            option.setupHours + part.quantity / option.unitsPerShift * getSetupSettings(seed).shiftHours
          );
          if (option.resource.planEnd && timing.end > Math.floor(option.resource.planEnd) + 1 + 1e-8) return [];
          if (override.routeMode === "keep" && (Math.abs(timing.start - part.requestedStart) > 1e-6 || part.preservedEnd !== void 0 && Math.abs(timing.end - part.preservedEnd) > 1e-6)) return [];
          return [{ id: part.id, resource: option, quantity: part.quantity, ...timing }];
        }).sort((a, b) => a.end - b.end || a.resource.resource.id.localeCompare(b.resource.resource.id));
        const selected = options[0];
        if (!selected) return [];
        tails.set(selected.resource.resource.id, selected.end);
        return [selected];
      });
      if (!parts.length || new Set(parts.map((part) => part.id)).size !== parts.length || placed.length !== parts.length || placed.reduce((sum, part) => sum + part.quantity, 0) !== source.quantity) {
        warnings.push({ code: "placement-conflict", product: source.product, batchId: source.id, message: `${source.product} \xB7 ${processLabelForError(process2)} ortak \u015Farj paylar\u0131 miktar veya kapasite ile uyu\u015Fmuyor. \xDCretim ak\u0131\u015F\u0131n\u0131 d\xFCzenle ile yeniden inceleyin.` });
        continue;
      }
      parallel = placed;
    }
    const earliestFinish = evaluated.find((option) => currentJob || !option.resource.planEnd || option.end <= Math.floor(option.resource.planEnd) + 1 + 1e-8);
    const preferred = process2 === "drilling" && !currentJob && !override && earliestFinish ? evaluated.filter((option) => option.start <= earliestFinish.start + 1e-8).sort((left, right) => left.priority - right.priority || left.end - right.end || left.resource.id.localeCompare(right.resource.id))[0] : earliestFinish;
    const due = sourceDueSerial(seed, source);
    let stageChoice = preferred;
    if (isPistonDownstream && !currentJob && !override && due !== void 0 && evaluated.length) {
      const firstSetupHours = calculateDownstreamSetup(process2, void 0, nextSetup, seed.flowSettings).hours;
      const seenResources = /* @__PURE__ */ new Set();
      const perResource = evaluated.filter((option) => {
        if (option.resource.planEnd && option.end > Math.floor(option.resource.planEnd) + 1 + 1e-8) return false;
        if (seenResources.has(option.resource.id)) return false;
        seenResources.add(option.resource.id);
        return true;
      }).map((option) => ({
        option,
        setupRank: downstreamSetupRank(process2, option, queueByResource.get(option.resource.id), nextSetup, pinnedProducts.get(option.resource.id), firstSetupHours),
        projectedReady: estimateDeliveryReadyFromStage(seed, master, source, { ...option, process: process2, resourceId: option.resource.id })
      }));
      if (perResource.length) {
        const onTime = perResource.filter((item2) => Math.floor(item2.projectedReady) <= Math.floor(due));
        let pool = onTime;
        if (!pool.length) {
          const earliestEnd = Math.min(...perResource.map((item2) => item2.option.end));
          pool = perResource.filter((item2) => item2.option.end <= earliestEnd + 1e-6);
        }
        const bestRank = Math.min(...pool.map((item2) => item2.setupRank));
        const ranked = pool.filter((item2) => item2.setupRank === bestRank);
        if (process2 === "drilling") {
          let chosenPool = ranked;
          if (bestRank > 0) {
            const bestRankedEnd = Math.min(...ranked.map((item2) => item2.option.end));
            const fasterIdle = pool.filter((item2) => {
              if (item2.setupRank <= bestRank) return false;
              const graceHours = Math.max(6, item2.option.setupHours + item2.option.protectedSetupHoursAfter);
              return item2.option.end + graceHours / 24 < bestRankedEnd - 1e-8;
            });
            if (fasterIdle.length) chosenPool = fasterIdle;
          }
          const earliestStart = Math.min(...chosenPool.map((item2) => item2.option.start));
          const equalStart = chosenPool.filter((item2) => item2.option.start <= earliestStart + 1e-8);
          stageChoice = (equalStart.length ? equalStart : chosenPool).sort((left, right) => left.option.setupHours - right.option.setupHours || left.option.priority - right.option.priority || left.option.end - right.option.end || left.option.resource.id.localeCompare(right.option.resource.id))[0].option;
        } else {
          stageChoice = ranked.sort((left, right) => left.option.setupHours - right.option.setupHours || left.option.start - right.option.start || left.option.end - right.option.end || left.option.priority - right.option.priority || left.option.resource.id.localeCompare(right.option.resource.id))[0].option;
        }
      }
    }
    const chosen = parallel && (parallel.length > 1 || override?.parallelAllocations) ? parallel[0].resource : stageChoice;
    if (!chosen) {
      warnings.push({ code: "missing-resource", product: source.product, batchId: source.id, message: `${source.product} \xB7 ${process2} i\xE7in kullan\u0131labilir i\u015F merkezi veya vardiya kapasitesi yok.` });
      continue;
    }
    const operation = {
      ...sourceSharedCharge(source) ? { sharedCharge: sourceSharedCharge(source) } : {},
      flowTargetEnd: "targetEnd" in chosen ? chosen.targetEnd : void 0,
      flowReason: "reason" in chosen ? chosen.reason : void 0,
      id: `${source.id}:${process2}`,
      batchId: source.id,
      product: source.product,
      family: source.masterProduct.family,
      quantity: currentJob?.remainingQuantity ?? source.quantity,
      process: process2,
      sequence: parameter.sequence,
      resourceId: chosen.resource.id,
      resourceName: chosen.resource.name,
      setupKey: parameter.setupKey,
      unitsPerShift: chosen.unitsPerShift,
      setupHours: currentJob?.setupHours ?? chosen.setupHours,
      protectedSetupHoursAfter: chosen.protectedSetupHoursAfter || void 0,
      runHours: chosen.runHours,
      waitWorkdaysBefore: effectiveWaitWorkdays,
      waitRuleLabel,
      readyAt,
      start: chosen.start,
      end: chosen.end,
      predecessorOperationId: predecessor?.id,
      requiresInterruptionConfirmation: activeLotInterruptions(seed, source.lot).length > 0,
      manualCandidate: activeLotInterruptions(seed, source.lot).length > 0 && !override && !currentJob,
      source: source.source,
      actual: false,
      current: Boolean(currentJob),
      workOrder: currentJob?.workOrder ?? source.workOrder,
      wipLotId: source.lot?.id,
      manualOverride: Boolean(override)
    };
    if (operation.flowReason) warnings.push({ code: "flow-target", product: source.product, batchId: source.id, message: `${source.product} \xB7 ${processLabelForError(process2)}: ${operation.flowReason}` });
    if (parallel && (parallel.length > 1 || override?.parallelAllocations)) {
      const sharedCharge = sourceSharedCharge(source) ?? { id: source.id, quantity: source.quantity };
      const portions = parallel.map((part) => ({
        ...operation,
        sharedCharge,
        parallelPortion: true,
        id: part.id ?? `${source.id}:${process2}:${part.resource.resource.id}`,
        resourceId: part.resource.resource.id,
        resourceName: part.resource.resource.name,
        quantity: part.quantity,
        start: part.start,
        end: part.end,
        unitsPerShift: part.resource.unitsPerShift,
        setupHours: part.resource.setupHours,
        runHours: part.quantity / part.resource.unitsPerShift * getSetupSettings(seed).shiftHours,
        flowTargetEnd: void 0,
        flowReason: void 0,
        readyAt: process2 === "filter-visual" ? readyAt : Math.max(readyAt, predecessor?.end ?? readyAt)
      }));
      for (const portion of portions) {
        scheduled.push(portion);
        lastOpByResource.set(portion.resourceId, portion);
        queueByResource.set(portion.resourceId, { tail: portion.end, ...nextSetup });
      }
      operationsByKey.set(`${source.id}:${process2}`, {
        ...operation,
        resourceId: "",
        quantity: source.quantity,
        start: Math.min(...portions.map((part) => part.start)),
        end: Math.max(...portions.map((part) => part.end))
      });
      continue;
    }
    const maxSplitSize = seed.productionArea === "cubuk-filtre" && !currentJob ? seed.processMasterData?.processMaxBatchSizes?.[process2] ?? 0 : 0;
    if (maxSplitSize > 0 && operation.quantity > maxSplitSize) {
      const chunks = splitByMaxBatchSize(operation.quantity, maxSplitSize);
      const sharedCharge = sourceSharedCharge(source) ?? { id: source.id, quantity: source.quantity };
      const calendar = processCalendarSeed(seed, chosen.resource.id);
      const machine = { id: chosen.resource.id, shiftFactor: chosen.resource.defaultShifts, finishOffset: 0 };
      const shiftHours = getSetupSettings(seed).shiftHours;
      let cursor = chosen.start;
      const splitOps = [];
      for (let chunkIndex = 0; chunkIndex < chunks.length; chunkIndex += 1) {
        const chunkQty = chunks[chunkIndex];
        const chunkSetup = chunkIndex === 0 ? chosen.setupHours : 0;
        const chunkRun = chunkQty / chosen.unitsPerShift * shiftHours;
        const chunkTimeline = addMachineCapacityHours(calendar, machine, cursor, chunkSetup + chunkRun);
        splitOps.push({
          ...operation,
          sharedCharge,
          parallelPortion: true,
          id: `${source.id}:${process2}:p${chunkIndex + 1}`,
          quantity: chunkQty,
          setupHours: chunkSetup,
          runHours: chunkRun,
          start: chunkTimeline.start,
          end: chunkTimeline.end
        });
        cursor = chunkTimeline.end;
      }
      for (const portion of splitOps) {
        scheduled.push(portion);
        lastOpByResource.set(portion.resourceId, portion);
      }
      if (process2 === "form-grinding" && !formResources.has(sourceChargeKey(source))) formResources.set(sourceChargeKey(source), chosen.resource.id);
      if (singleMachine && !singleMachineResources.has(singleProductKey)) singleMachineResources.set(singleProductKey, chosen.resource.id);
      const lastPortion = splitOps[splitOps.length - 1];
      operationsByKey.set(`${source.id}:${process2}`, { ...operation, start: splitOps[0].start, end: lastPortion.end });
      if (chosen.gapIndex < 0) queueByResource.set(chosen.resource.id, { tail: lastPortion.end, ...nextSetup });
      continue;
    }
    scheduled.push(operation);
    lastOpByResource.set(operation.resourceId, operation);
    if (process2 === "form-grinding" && seed.productionArea === "cubuk-filtre" && !formResources.has(sourceChargeKey(source))) formResources.set(sourceChargeKey(source), operation.resourceId);
    if (singleMachine && !singleMachineResources.has(singleProductKey)) singleMachineResources.set(singleProductKey, operation.resourceId);
    if (override?.routeMode === "keep" && !currentJob && (Math.abs(operation.start - (override.preservedStart ?? override.requestedStart)) > 1e-8 || Math.abs(operation.end - (override.preservedEnd ?? operation.end)) > 1e-8)) warnings.push({ code: "placement-conflict", product: source.product, batchId: source.id, message: `${source.workOrder || source.product} \xB7 ${processLabelForError(process2)} mevcut yerle\u015Fimi de\u011Fi\u015Fen girdilerle korunam\u0131yor. \xDCretim ak\u0131\u015F\u0131n\u0131 d\xFCzenle ile yeniden inceleyin.` });
    operationsByKey.set(`${source.id}:${process2}`, operation);
    if (chosen.gapIndex >= 0) {
      if (chosen.previousOperation) chosen.previousOperation.protectedSetupHoursAfter = void 0;
    } else {
      queueByResource.set(chosen.resource.id, { tail: operation.end, ...nextSetup });
    }
  }
  if (process2 === "gtm" && seed.productionArea === "cubuk-filtre") {
    const groups = /* @__PURE__ */ new Map();
    for (const op of scheduled) if (op.sharedCharge && op.product === "F.00V.P01.309") {
      const key = op.sharedCharge.id;
      groups.set(key, [...groups.get(key) ?? [], op]);
    }
    for (const group of groups.values()) {
      if (new Set(group.map((o) => o.resourceId)).size < 2 || group.some((o) => o.actual || o.current || o.parallelPortion)) continue;
      const finish = Math.max(...group.map((o) => o.end));
      for (const op of group) {
        if (op.end >= finish - 1e-8 || op.protectedSetupHoursAfter || overridesByBatch.get(op.batchId)?.some((o) => o.process === process2 && o.routeMode !== "automatic")) continue;
        const resource = processResource(master, op.resourceId);
        const calendar = processCalendarSeed(seed, op.resourceId);
        const machine = { id: op.resourceId, shiftFactor: resource.defaultShifts, finishOffset: 0 };
        let low = op.start;
        const limit = Math.min(
          finish,
          resource.planEnd ? Math.floor(resource.planEnd) + 1 : Infinity,
          ...scheduled.filter((other) => other.resourceId === op.resourceId && other.start >= op.end - 1e-8 && other !== op).map((o) => o.start)
        );
        if (limit <= op.end + 1e-8) continue;
        let high = limit;
        for (let i = 0; i < 32; i++) {
          const mid = (low + high) / 2;
          const timing = addMachineCapacityHours(calendar, machine, mid, op.setupHours + op.runHours);
          if (timing.end > limit) high = mid;
          else {
            low = mid;
            if (timing.end > op.end) {
              op.start = timing.start;
              op.end = timing.end;
            }
          }
        }
      }
    }
  }
  return scheduled;
}
var FILTER_PARALLEL_PROCESSES = /* @__PURE__ */ new Set(["diameter-grinding", "form-grinding", "milling", "filter-visual"]);
function isFilterParallelProcess(seed, process2) {
  return seed.productionArea === "cubuk-filtre" && FILTER_PARALLEL_PROCESSES.has(process2);
}
function processLabelForError(process2) {
  return process2 === "gkm" ? "GKM" : processLabel(process2).toLocaleLowerCase("tr-TR");
}
function processGapDiagnostics(seed, master, operations) {
  const gaps = [];
  const shiftHours = getSetupSettings(seed).shiftHours;
  for (const resource of master.resources.filter((item) => item.process !== "turning")) {
    const queue = operations.filter((operation) => !operation.actual && operation.resourceId === resource.id).sort((left, right) => left.start - right.start || left.id.localeCompare(right.id));
    for (let index = 1; index < queue.length; index += 1) {
      const previous = queue[index - 1];
      const next = queue[index];
      if (next.start <= previous.end + 1e-8) continue;
      let code2 = "no-eligible-wip";
      let message = `Bu aral\u0131kta ${resource.id} i\xE7in uygun ve haz\u0131r yar\u0131 mam\xFCl yoktu; s\u0131radaki i\u015F ${next.product} oldu.`;
      if (next.readyAt > previous.end + 1e-8) {
        if (next.waitWorkdaysBefore > 0) {
          code2 = "route-wait";
          message = `${next.product}, rota gere\u011Fi ${next.waitWorkdaysBefore} i\u015F g\xFCn\xFC bekledikten sonra ${resource.id} i\xE7in haz\u0131r oldu.`;
        } else {
          code2 = "upstream-not-ready";
          message = `${next.product} \xF6nceki operasyonu tamamlanmad\u0131\u011F\u0131 i\xE7in bu aral\u0131kta ${resource.id} \xFCzerinde ba\u015Flat\u0131lamad\u0131.`;
        }
      } else {
        const calendarSeed = processCalendarSeed(seed, resource.id);
        const openHours = machineCapacityHoursBetween(
          calendarSeed,
          { id: resource.id, shiftFactor: resource.defaultShifts },
          previous.end,
          next.start
        );
        if (openHours <= 1e-6) {
          const startDay = Math.floor(previous.end);
          const endDay = Math.floor(next.start);
          const days = Array.from({ length: Math.max(1, endDay - startDay + 1) }, (_, offset) => startDay + offset);
          const closed = days.map((serial2) => ({ serial: serial2, capacity: machineDayCapacity(calendarSeed, { id: resource.id, shiftFactor: resource.defaultShifts }, serial2) })).find(({ capacity }) => capacity.shifts === 0);
          if (closed) {
            code2 = closed.capacity.kind === "maintenance" ? "maintenance" : closed.capacity.kind === "shift" ? "zero-shift" : "closed-day";
            message = `${closed.capacity.label} nedeniyle ${resource.id} kapasitesi kapal\u0131yd\u0131; i\u015F ilk \xE7al\u0131\u015F\u0131labilir zamana ta\u015F\u0131nd\u0131.`;
          } else {
            const capacity = machineDayCapacity(calendarSeed, { id: resource.id, shiftFactor: resource.defaultShifts }, startDay);
            const windowEnd = startDay + capacity.shifts * shiftHours / 24;
            if (capacity.shifts > 0 && previous.end >= windowEnd - 1e-8) {
              code2 = "daily-capacity";
              message = `${resource.id} i\xE7in g\xFCnl\xFCk ${capacity.shifts} vardiyal\u0131k kapasite doldu; s\u0131radaki i\u015F bir sonraki \xE7al\u0131\u015Fma penceresinde ba\u015Flad\u0131.`;
            }
          }
        }
      }
      gaps.push({ id: `${resource.id}:${previous.id}:${next.id}`, process: resource.process, resourceId: resource.id, start: previous.end, end: next.start, code: code2, message });
    }
  }
  return gaps;
}
var stagePlanContexts = /* @__PURE__ */ new WeakMap();
function finalizeDownstreamProcessPlan(seed, result, ctx, stageResults) {
  const { master, sources, representedBatchIds, baseOperations, baseWarnings, stageOrder } = ctx;
  const warnings = [...baseWarnings];
  const downstream = [];
  for (const process2 of stageOrder) {
    const stage = stageResults.get(process2);
    if (!stage) continue;
    warnings.push(...stage.warnings);
    downstream.push(...stage.operations);
  }
  const operations = [...baseOperations, ...downstream].sort((left, right) => left.start - right.start || left.sequence - right.sequence || Number(right.actual) - Number(left.actual) || left.id.localeCompare(right.id));
  const jobs = sources.map((source) => {
    const route = operations.filter((operation) => operation.batchId === source.id).sort((left, right) => left.sequence - right.sequence || Number(right.actual) - Number(left.actual) || left.end - right.end);
    const completion2 = route.at(-1)?.end ?? source.releaseAt;
    const customRouteComplete = !source.masterProduct.route || source.masterProduct.route.length > 0 && !warnings.some((warning) => warning.product === source.product && warning.code === "invalid-route") && source.masterProduct.route.every((process2) => route.some((operation) => (operation.recordedProcess ?? operation.process) === process2) || source.lot?.manualReceipt?.completedProcesses.includes(process2) || source.assumedCompletedProcesses?.includes(process2)) && source.lot?.stage !== "on-hold" && source.lot?.stage !== "unclassified";
    const deliveryReadyAt = !customRouteComplete ? 0 : source.lot?.stage === "delivery-ready" ? source.lot.readyAt : source.masterProduct.route || route.some((operation) => operation.process === "gkm") ? routedDeliveryReadyAt(seed, completion2, source.masterProduct.family, route.at(-1)?.process) : 0;
    return {
      batchId: source.id,
      source: source.source,
      workOrder: source.workOrder,
      wipLotId: source.lot?.id,
      stockOpeningGroupId: source.stockOpeningGroupId,
      assumedCompletedProcesses: source.assumedCompletedProcesses,
      product: source.product,
      family: source.masterProduct.family,
      quantity: source.quantity,
      turningMachineId: route.find((operation) => operation.process === "turning")?.resourceId ?? source.batch?.machineId ?? source.machine?.id ?? "",
      operations: route,
      completion: completion2,
      deliveryReadyAt
    };
  });
  const represented = new Set(jobs.map((job) => job.batchId));
  const addMissing = (job) => {
    if (represented.has(job.batchId)) return;
    jobs.push(job);
    represented.add(job.batchId);
    operations.push(...job.operations);
  };
  for (const lot of seed.wipLots ?? []) if (lot.availableQuantity > 0 && lot.stage !== "delivered" && lot.stage !== "scrapped") {
    addMissing({ batchId: lot.id, source: "wip", workOrder: lot.workOrder, wipLotId: lot.id, product: lot.product, family: lot.family, quantity: lot.availableQuantity, turningMachineId: lot.completedSteps?.find((step) => step.process === "turning")?.resourceId ?? "", operations: actualWipOperations(lot, processMasterDataForProduct(master, lot.product)), completion: 0, deliveryReadyAt: 0 });
  }
  for (const machine of seed.machines ?? []) if (machine.currentJob.product && machine.currentJob.quantity > 0) {
    addMissing({ batchId: `current:${machine.id}`, source: "current-turning", workOrder: machine.currentJob.workOrder, product: machine.currentJob.product, family: processMasterDataForProduct(master, machine.currentJob.product)?.family ?? "piston", familyKnown: Boolean(processMasterDataForProduct(master, machine.currentJob.product)), quantity: machine.currentJob.quantity, turningMachineId: machine.id, operations: [], completion: 0, deliveryReadyAt: 0 });
  }
  for (const batch of result.batches) if (batch.status === "planned" && batch.quantity > 0 && !representedBatchIds.has(batch.id)) {
    addMissing({ batchId: batch.id, source: "turning-plan", workOrder: batch.workOrder ?? "", product: batch.product, family: processMasterDataForProduct(master, batch.product)?.family ?? "piston", familyKnown: Boolean(processMasterDataForProduct(master, batch.product)), quantity: batch.quantity, turningMachineId: batch.machineId, operations: [], completion: 0, deliveryReadyAt: 0 });
  }
  for (const job of jobs) Object.assign(job, describeProcessRoute(seed, job, warnings));
  const queueEntries = processQueueEntries(seed, jobs, operations);
  const completion = Math.max(0, ...jobs.map((job) => job.completion));
  const deliveryCompletion = Math.max(0, ...jobs.map((job) => job.deliveryReadyAt));
  const gaps = processGapDiagnostics(seed, master, downstream);
  const plan = { state: operations.length ? "planned" : "empty", operations, jobs, warnings, gaps, completion, deliveryCompletion, queueEntries };
  stagePlanContexts.set(plan, { ...ctx, stageResults });
  return plan;
}
var lastDownstreamExecution = null;
function downstreamBaseInputKey(seed, result) {
  return JSON.stringify([
    seed.productionArea,
    filterSingleMachineThreshold(seed),
    wipPlanStartFloor(seed),
    seed.processMasterData,
    seed.machines,
    seed.wipLots,
    seed.processCurrentJobs,
    seed.productionInterruptions,
    seed.flowSettings,
    seed.processWaitSettings,
    seed.setupSettings,
    seed.holidays,
    seed.calendarEvents,
    seed.orders,
    seed.activePlanRun?.scope?.endDate,
    seed.activePlanRun?.optimizationGoal,
    seed.activePlanRun?.deliveryDeduction?.items,
    seed.customerDemand?.snapshotDate,
    (seed.productionHistory ?? []).filter((entry) => entry.inventoryStatus === "delivered" && entry.completedQuantity > 0).map((entry) => [entry.id, entry.completedQuantity, effectiveDeliveryTimestamp(entry)]),
    seed.processStockSettings?.opening,
    seed.processStockSettings?.openingDate,
    (seed.products ?? []).map((item) => [item.product, item.batchSize]),
    result.batches
  ]);
}
function downstreamStageInputKey(seed, process2, fullOrder) {
  const enabled = seed.plannedThroughProcess === void 0 || fullOrder.indexOf(process2) <= fullOrder.indexOf(seed.plannedThroughProcess);
  const overrides = (seed.processOperationOverrides ?? []).filter((item) => item.process === process2);
  return JSON.stringify([enabled, overrides]);
}
function buildDownstreamBaseContext(seed, result, includeInterruptedCandidates) {
  const master = seed.processMasterData ?? { version: 0, source: { kind: "one-time-foundation", files: [], calculatedOnce: "" }, machineCodeStandard: [], products: [], resources: [] };
  const baseWarnings = validateProcessMasterData(master);
  const sources = [];
  for (const lot of (seed.wipLots ?? []).filter((item) => item.availableQuantity > 0 && item.stage !== "delivered" && item.stage !== "scrapped")) {
    const masterProduct = processMasterDataForProduct(master, lot.product);
    if (!masterProduct) {
      baseWarnings.push({ code: "missing-product", product: lot.product, batchId: lot.id, message: `${lot.product} yar\u0131 mam\xFCl\xFC i\xE7in downstream \xFCr\xFCn rotas\u0131 bulunamad\u0131.` });
      continue;
    }
    sources.push({
      id: lot.id,
      source: "wip",
      product: lot.product,
      quantity: lot.availableQuantity,
      workOrder: lot.workOrder,
      releaseAt: lot.readyAt,
      nextProcess: lot.stage === "on-hold" || lot.stage === "unclassified" ? void 0 : lot.nextProcess,
      lot,
      masterProduct
    });
  }
  const openingRows = seed.processStockSettings?.opening ?? [];
  if (openingRows.length) {
    const rankedDemand = rankedDemandProductMap(seed);
    const groupOrder = seed.productionArea === "cubuk-filtre" ? ["visual-front", "mill-front", "form-front"] : ["visual-front", "drilling-end", "turning-end"];
    const openingRelease = inputDateSerial2(seed.processStockSettings?.openingDate ?? "") || wipPlanStartFloor(seed);
    const batchSizeByProduct = new Map((seed.products ?? []).map((item) => [item.product.trim().toUpperCase(), item.batchSize]));
    for (const [code2, info] of rankedDemand.entries()) {
      const productRows = openingRows.filter((row) => row.quantity > 0 && row.groupId !== "warehouse" && row.product.trim().toUpperCase() === code2).sort((left, right) => {
        const li = groupOrder.indexOf(left.groupId), ri = groupOrder.indexOf(right.groupId);
        return (li < 0 ? 99 : li) - (ri < 0 ? 99 : ri) || left.groupId.localeCompare(right.groupId);
      });
      if (!productRows.length) continue;
      const masterProduct = processMasterDataForProduct(master, code2);
      if (!masterProduct) continue;
      const effectiveRoute = masterProduct.family === "cubuk-filtre" ? effectiveProductRoute(masterProduct, void 0) : productProcessRoute(masterProduct);
      let remainingDemand = info.demand;
      const batchSize = batchSizeByProduct.get(code2) ?? 0;
      for (const row of productRows) {
        if (remainingDemand <= 0) break;
        const entryProcess = openingStockEntryProcess(seed.productionArea, row.groupId, effectiveRoute);
        if (!entryProcess) continue;
        const entryIndex = effectiveRoute.indexOf(entryProcess);
        const plannedQuantity = Math.min(row.quantity, remainingDemand);
        if (plannedQuantity <= 0) continue;
        remainingDemand -= plannedQuantity;
        const assumedCompletedProcesses = effectiveRoute.slice(0, entryIndex);
        const parts = splitOpeningStockQuantities(plannedQuantity, batchSize);
        parts.forEach((partQty, index) => {
          sources.push({
            id: `stock-opening:${row.groupId}:${code2}:${index + 1}`,
            source: "wip",
            product: code2,
            quantity: partQty,
            workOrder: "Yar\u0131 mam\xFCl sto\u011Fu",
            releaseAt: openingRelease,
            nextProcess: entryProcess,
            stockOpeningGroupId: row.groupId,
            assumedCompletedProcesses,
            masterProduct
          });
        });
      }
    }
  }
  const representedBatchIds = new Set((seed.wipLots ?? []).map((lot) => lot.sourceBatchId).filter(Boolean));
  for (const machine of (seed.machines ?? []).filter((item) => item.currentJob.product && item.currentJob.quantity > 0 && item.currentJob.end > 0)) {
    const product = machine.currentJob.product.trim().toUpperCase();
    const masterProduct = processMasterDataForProduct(master, product);
    if (!masterProduct) {
      baseWarnings.push({ code: "missing-product", product, batchId: `current:${machine.id}`, message: `${product} mevcut torna i\u015Fi i\xE7in downstream \xFCr\xFCn rotas\u0131 bulunamad\u0131.` });
      continue;
    }
    sources.push({
      id: `current:${machine.id}`,
      source: "current-turning",
      product,
      quantity: machine.currentJob.quantity,
      workOrder: machine.currentJob.workOrder ?? "",
      releaseAt: machine.currentJob.end,
      nextProcess: hasActiveProductionInterruption(seed, machine.currentJob.batchId, machine.currentJob.interruptionId) ? void 0 : productProcessRoute(masterProduct).find((process2) => process2 !== "turning"),
      machine,
      masterProduct
    });
  }
  for (const batch of result.batches.filter((item) => item.status === "planned" && item.quantity > 0 && item.end > 0)) {
    if (representedBatchIds.has(batch.id)) continue;
    const masterProduct = processMasterDataForProduct(master, batch.product);
    if (!masterProduct) {
      baseWarnings.push({ code: "missing-product", product: batch.product, batchId: batch.id, message: `${batch.product} i\xE7in downstream \xFCr\xFCn rotas\u0131 bulunamad\u0131.` });
      continue;
    }
    sources.push({ id: batch.id, source: "turning-plan", product: batch.product, quantity: batch.quantity, workOrder: batch.workOrder ?? "", releaseAt: batch.end, nextProcess: hasActiveProductionInterruption(seed, batch.id, batch.interruptionId) ? void 0 : productProcessRoute(masterProduct).find((process2) => process2 !== "turning"), batch, masterProduct });
  }
  for (const source of sources) {
    if (source.masterProduct.family !== "cubuk-filtre") continue;
    const turningId = source.machine?.id ?? source.batch?.machineId ?? source.lot?.completedSteps.find((s) => s.process === "turning")?.resourceId;
    const route = effectiveProductRoute(source.masterProduct, turningId);
    source.masterProduct = { ...source.masterProduct, route, processes: source.masterProduct.processes.filter((p) => route.includes(p.process)) };
    if (source.source !== "wip" && source.nextProcess) source.nextProcess = route.find((p) => p !== "turning");
  }
  const sourceRank = (source) => source === "wip" ? 0 : source === "current-turning" ? 1 : 2;
  sources.sort((left, right) => sourceRank(left.source) - sourceRank(right.source) || left.releaseAt - right.releaseAt || left.id.localeCompare(right.id));
  assignSourceDueDates(seed, sources);
  const baseOperationsByKey = /* @__PURE__ */ new Map();
  const baseOperations = sources.flatMap((source) => source.source === "wip" ? actualWipOperations(source.lot, source.masterProduct) : [turningOperation(seed, source)]);
  for (const operation of baseOperations) baseOperationsByKey.set(`${operation.batchId}:${operation.process}`, operation);
  const stageOrder = productionProcessOrder(seed).filter((process2) => process2 !== "turning");
  return { master, sources, representedBatchIds, baseOperations, baseWarnings, baseOperationsByKey, stageOrder, includeInterruptedCandidates };
}
function buildDownstreamProcessPlan(seed, result, includeInterruptedCandidates = false) {
  const baseKey = downstreamBaseInputKey(seed, result);
  const fullOrder = productionProcessOrder(seed);
  const canReuseBase = Boolean(
    lastDownstreamExecution && lastDownstreamExecution.baseKey === baseKey && lastDownstreamExecution.includeInterruptedCandidates === includeInterruptedCandidates
  );
  const ctx = canReuseBase ? lastDownstreamExecution.ctx : buildDownstreamBaseContext(seed, result, includeInterruptedCandidates);
  const stageResults = /* @__PURE__ */ new Map();
  const stageKeys = /* @__PURE__ */ new Map();
  let firstChangedIndex = 0;
  if (canReuseBase) {
    while (firstChangedIndex < ctx.stageOrder.length) {
      const process2 = ctx.stageOrder[firstChangedIndex];
      const key = downstreamStageInputKey(seed, process2, fullOrder);
      const cached = lastDownstreamExecution.stageResults.get(process2);
      if (lastDownstreamExecution.stageKeys.get(process2) !== key || !cached) break;
      stageResults.set(process2, cached);
      stageKeys.set(process2, key);
      firstChangedIndex += 1;
    }
    if (firstChangedIndex === ctx.stageOrder.length && lastDownstreamExecution.plan) {
      return lastDownstreamExecution.plan;
    }
  }
  const currentOperationsByKey = new Map(
    firstChangedIndex === 0 ? ctx.baseOperationsByKey : stageResults.get(ctx.stageOrder[firstChangedIndex - 1]).operationsByKeyAfter
  );
  for (let i = firstChangedIndex; i < ctx.stageOrder.length; i += 1) {
    const process2 = ctx.stageOrder[i];
    const stageWarnings = [];
    const stageOps = scheduleStage(seed, ctx.master, process2, ctx.sources, currentOperationsByKey, stageWarnings, includeInterruptedCandidates);
    stageResults.set(process2, {
      operations: stageOps,
      warnings: stageWarnings,
      operationsByKeyAfter: new Map(currentOperationsByKey)
    });
    stageKeys.set(process2, downstreamStageInputKey(seed, process2, fullOrder));
  }
  const plan = finalizeDownstreamProcessPlan(seed, result, ctx, stageResults);
  lastDownstreamExecution = {
    baseKey,
    includeInterruptedCandidates,
    ctx,
    stageKeys,
    stageResults,
    plan
  };
  return plan;
}

// lib/process-stock.ts
function stockGroups(area) {
  return area === "cubuk-filtre" ? [
    { id: "form-front", label: "Form Ta\u015Flama \xF6n\xFCnde \xB7 Torna + \xC7ap Ta\u015Flama", nextProcesses: ["turning", "gtm", "diameter-grinding", "form-grinding"], min: 102199, max: 199953 },
    { id: "mill-front", label: "Freze \xF6n\xFC \xB7 Form Ta\u015Flama + \xD6l\xE7me", nextProcesses: ["measuring", "milling"], min: 13331, max: 44434 },
    { id: "visual-front", label: "Is\u0131l \u0130\u015Flem + G\xF6z Kontrol\xFC", nextProcesses: ["final-inspection", "filter-visual"], min: 84425, max: 124415 },
    { id: "warehouse", label: "Ambar + BB", nextProcesses: [], min: 112600, max: 284760 }
  ] : [
    { id: "turning-end", label: "Torna sonu", nextProcesses: ["drilling"], min: 7372, max: 20412 },
    { id: "drilling-end", label: "TBT sonu", nextProcesses: ["deburring"], min: 5671, max: 11340 },
    { id: "visual-front", label: "GK \xF6n\xFC", nextProcesses: ["gkm"], min: 5671, max: 14742 },
    { id: "warehouse", label: "Ambar + Konsinye", nextProcesses: [], min: 56702, max: 113402 }
  ];
}
function validateProcessStockSettings(value, area) {
  const fail2 = () => {
    throw new Error("Stok ayarlar\u0131n\u0131 kontrol edin: adetler tam say\u0131, min \u2264 max ve \u0131skarta %0\u2013100 olmal\u0131d\u0131r.");
  };
  const groups = new Set(stockGroups(area).map((group) => group.id));
  if (!value || value.version !== 1 || !Array.isArray(value.limits) || !Array.isArray(value.scrap) || !Array.isArray(value.opening) || value.scrap.length > 1e3 || value.opening.length > 1e3) return fail2();
  const keys = /* @__PURE__ */ new Set();
  for (const row of value.limits) {
    if (!row || !groups.has(row.groupId) || keys.has(row.groupId) || ![row.min, row.max].every((n) => Number.isSafeInteger(n) && n >= 0) || row.min > row.max) return fail2();
    keys.add(row.groupId);
  }
  if (keys.size !== groups.size) return fail2();
  keys.clear();
  for (const row of value.scrap) {
    if (!row) return fail2();
    const key = `${row.groupId}:${row.product}`;
    if (!row || !groups.has(row.groupId) || typeof row.product !== "string" || !/^[A-Z0-9][A-Z0-9._/-]{1,63}$/.test(row.product) || keys.has(key) || !Number.isFinite(row.percent) || row.percent < 0 || row.percent > 100) return fail2();
    keys.add(key);
  }
  keys.clear();
  for (const row of value.opening) {
    if (!row) return fail2();
    const key = `${row.groupId}:${row.product}`;
    if (!row || !groups.has(row.groupId) || typeof row.product !== "string" || !/^[A-Z0-9][A-Z0-9._/-]{1,63}$/.test(row.product) || keys.has(key) || !Number.isSafeInteger(row.quantity) || row.quantity < 0) return fail2();
    keys.add(key);
  }
  if (value.opening.some((row) => row.quantity > 0) && (!/^\d{4}-\d{2}-\d{2}$/.test(value.openingDate) || !Number.isFinite(Date.parse(value.openingDate)) || new Date(value.openingDate).toISOString().slice(0, 10) !== value.openingDate)) return fail2();
  if (value.cpmReconciledAt !== void 0 && (typeof value.cpmReconciledAt !== "string" || value.cpmReconciledAt.length === 0 || value.cpmReconciledAt.length > 64 || !Number.isFinite(Date.parse(value.cpmReconciledAt)) || !/(?:Z|[+-]\d{2}:?\d{2})$/i.test(value.cpmReconciledAt))) {
    throw new Error("CPM stok uzla\u015Ft\u0131rma zaman\u0131 ge\xE7ersiz.");
  }
  if (value.openingProvenance !== void 0) {
    if (!value.openingProvenance || typeof value.openingProvenance !== "object" || Array.isArray(value.openingProvenance)) {
      throw new Error("Stok kaynak bilgisi ge\xE7ersiz.");
    }
    const entries = Object.entries(value.openingProvenance);
    if (entries.length > 2e3) throw new Error("Stok kaynak bilgisi ge\xE7ersiz.");
    for (const [key, prov] of entries) {
      const sep = key.indexOf(":");
      if (sep <= 0) throw new Error("Stok kaynak anahtar\u0131 ge\xE7ersiz.");
      const groupId = key.slice(0, sep);
      const product = key.slice(sep + 1);
      if (!groups.has(groupId) || !/^[A-Z0-9][A-Z0-9._/-]{1,63}$/.test(product)) {
        throw new Error("Stok kaynak grubu / \xFCr\xFCn\xFC ge\xE7ersiz.");
      }
      validateCpmFieldProvenance(prov);
    }
  }
  return structuredClone(value);
}

// lib/cpm.ts
var CPM_DOWNSTREAM_AUTO_COMPLETE_MIN_RATIO = 0.97;
var CPM_GKM_AUTO_COMPLETE_MIN_RATIO = 0.95;
function cpmProcessCode(process2) {
  return process2 === "drilling" ? "040" : process2 === "deburring" ? "060" : process2 === "gkm" ? "290" : void 0;
}
function packageShare(seed, doc) {
  if (doc.packageReview) return null;
  const saved = seed.productionHistory?.filter((h2) => h2.cpm145hLineId === doc.lineId) ?? [];
  if (!saved.length) return doc.ownQuantity ?? doc.quantity;
  const [h] = saved;
  if (saved.length !== 1 || h.inventoryStatus !== "delivered" || receiptKey(h.workOrder, h.product) !== receiptKey(doc.trace, doc.product) || h.cpm145hDocumentAt !== doc.documentAt || (h.cpm145hDocumentQuantity ?? h.completedQuantity) !== doc.quantity || doc.ownQuantity != null && doc.ownQuantity !== h.completedQuantity) return null;
  if (h.cpm145hDocumentQuantity == null) return h.completedQuantity;
  if (!h.cpm145hPackageNumber || doc.packageNumber && h.cpm145hPackageNumber !== doc.packageNumber || !Number.isSafeInteger(h.completedQuantity) || h.completedQuantity <= 0 || h.completedQuantity > doc.quantity || h.wipAllocations?.length !== 1 || h.wipAllocations[0].quantity !== h.completedQuantity || !seed.wipLots?.some((l) => l.id === h.wipAllocations[0].lotId && l.deliveredQuantity === h.completedQuantity && receiptKey(l.workOrder, l.product) === receiptKey(doc.trace, doc.product))) return null;
  return h.completedQuantity;
}
function receiptKey(wo, product) {
  return JSON.stringify([(wo ?? "").trim(), product.trim().toUpperCase()]);
}
function conflictingReceiptKeys(workOrders) {
  const owners = /* @__PURE__ */ new Map();
  const orders = /* @__PURE__ */ new Set();
  const conflicts = /* @__PURE__ */ new Set();
  for (const wo of workOrders) {
    const id = receiptKey(wo.uretimNo, wo.product);
    if (orders.has(id)) conflicts.add(id);
    orders.add(id);
    for (const line of wo.warehouse145hDocuments ?? []) {
      const prior = owners.get(line.lineId?.trim());
      if (prior && prior !== id) {
        conflicts.add(prior);
        conflicts.add(id);
      }
      owners.set(line.lineId?.trim(), id);
    }
  }
  return conflicts;
}
function warehouse145hEvidence(wo, capturedAt) {
  const docs = wo?.warehouse145hDocuments;
  const review = { status: "review", quantity: null, lines: [] };
  if (wo?.warehouse145hStatus === "schema-mismatch") return { ...review, status: "schema-mismatch" };
  if (wo?.warehouse145hStatus === "review" || wo?.otherStockMovements?.some((m) => m.source.trim().toUpperCase() === "145H")) return review;
  if (wo?.warehouse145hStatus !== "read" || !docs) return { ...review, status: "unavailable" };
  if (!docs.length) return { status: "empty", quantity: 0, lines: [] };
  if (!Number.isFinite(Date.parse(capturedAt)) || docs.length > 64) return review;
  const unique3 = /* @__PURE__ */ new Map();
  for (const doc of docs) {
    const date = doc.documentAt;
    const day = date?.slice(0, 10);
    const ms = Date.parse(date?.length === 10 ? date + "T00:00:00+03:00" : date);
    if (!doc.source?.trim() || doc.source.trim().toUpperCase() === "145H" || doc.cancellationCode !== "0" || !doc.lineId?.trim() || doc.destination !== "145H" || !doc.trace?.trim() || !doc.product?.trim() || doc.trace.trim() !== wo.uretimNo.trim() || doc.product.trim().toUpperCase() !== wo.product.trim().toUpperCase() || !Number.isSafeInteger(doc.quantity) || !doc.quantity || Math.abs(doc.quantity) > 1e9 || !/^\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:\d{2}))?$/.test(date) || !Number.isFinite(ms) || ms > Date.parse(capturedAt) || !Number.isFinite(Date.parse(day)) || new Date(day).toISOString().slice(0, 10) !== day) return review;
    if ((doc.ownQuantity != null || doc.packageNumber != null) && (!/^RZ[0-9]+$/.test(doc.packageNumber ?? "") || !Number.isSafeInteger(doc.ownQuantity) || doc.ownQuantity <= 0 || doc.ownQuantity > doc.quantity || doc.packageReview)) return review;
    const key = doc.lineId.trim();
    const existing = unique3.get(key);
    if (existing && (existing.source !== doc.source || existing.documentAt !== date || existing.quantity !== doc.quantity || existing.packageNumber !== doc.packageNumber || existing.ownQuantity !== doc.ownQuantity || existing.packageReview !== doc.packageReview)) return review;
    unique3.set(key, doc);
  }
  const lines = [...unique3.values()].sort((a, b) => a.documentAt.localeCompare(b.documentAt));
  const quantity2 = lines.reduce((sum, doc) => sum + doc.quantity, 0);
  return { status: lines.some((d) => d.quantity < 0) ? "review" : "confirmed", quantity: quantity2, lines };
}
var CPM_EFFECTIVE_SHIFT_SECONDS = 25200 * 0.85;

// lib/shipment-stock.ts
var keyOf = (row) => receiptKey(row.workOrder, row.product);
function indexRows(rows) {
  const groups = /* @__PURE__ */ new Map();
  for (const row of rows) {
    if (!row.workOrder?.trim()) continue;
    const key = keyOf(row);
    const group = groups.get(key) ?? [];
    group.push(row);
    groups.set(key, group);
  }
  return groups;
}
function receiptGroups(seed, snapshot) {
  const groups = new Map((seed.shipmentEvidence ?? []).map((row) => [keyOf(row), row]));
  if (snapshot?.area !== (seed.productionArea ?? "torna") || !Number.isFinite(Date.parse(snapshot.capturedAt))) return groups;
  const conflicts = conflictingReceiptKeys(snapshot.workOrders);
  for (const order of snapshot.workOrders) {
    const workOrder = order.uretimNo.trim(), product = order.product.trim().toUpperCase();
    if (snapshot.area === "cubuk-filtre" && !workOrder.startsWith("230-")) continue;
    const key = receiptKey(workOrder, product);
    const proof = warehouse145hEvidence(order, snapshot.capturedAt);
    if (conflicts.has(key) || proof.status === "review") {
      groups.set(key, { workOrder, product, lines: [], review: true });
    } else if (proof.status === "empty") groups.delete(key);
    else if (proof.status === "confirmed") {
      const prior = groups.get(key);
      const lines = proof.lines.map((line) => {
        const old = prior?.lines.find((d) => d.lineId === line.lineId && d.quantity === line.quantity && d.documentAt === line.documentAt && d.source === line.source);
        return !line.packageReview && line.ownQuantity == null && old?.ownQuantity ? old : line;
      });
      groups.set(key, { workOrder, product, lines });
    }
  }
  return groups;
}
function unpostedShipmentLines(seed, snapshot) {
  if (!snapshot && !seed.shipmentEvidence?.length) return [];
  const groups = receiptGroups(seed, snapshot);
  const targets = new Set([...groups.values()].map((g) => g.workOrder));
  const history = indexRows((seed.productionHistory ?? []).filter((h) => targets.has(h.workOrder?.trim())));
  const unposted = [];
  for (const group of groups.values()) {
    if (group.review || !group.lines.length) continue;
    const shares = group.lines.map((doc) => packageShare(seed, doc));
    if (shares.some((q) => q == null)) continue;
    const key = keyOf(group);
    const saved = history.get(key) ?? [];
    const delivered = saved.filter((h) => h.inventoryStatus === "delivered" && h.completedQuantity > 0);
    const posted = delivered.reduce((n, h) => n + h.completedQuantity, 0);
    const postedByLine = /* @__PURE__ */ new Map();
    for (const entry of delivered) {
      if (!entry.cpm145hLineId) continue;
      postedByLine.set(entry.cpm145hLineId, (postedByLine.get(entry.cpm145hLineId) ?? 0) + entry.completedQuantity);
    }
    const remaining = [];
    let matchedPosted = 0;
    for (let i = 0; i < group.lines.length; i += 1) {
      const line = group.lines[i];
      const share = Math.max(0, Math.trunc(shares[i]));
      const availableById = postedByLine.get(line.lineId) ?? 0;
      const byId = Math.min(share, availableById);
      remaining.push(share - byId);
      postedByLine.set(line.lineId, availableById - byId);
      matchedPosted += byId;
    }
    let unlinkedPosted = Math.max(0, posted - matchedPosted);
    for (let i = 0; i < remaining.length && unlinkedPosted > 0; i += 1) {
      const take = Math.min(remaining[i], unlinkedPosted);
      remaining[i] -= take;
      unlinkedPosted -= take;
    }
    const workOrder = group.workOrder.trim();
    const product = group.product.trim().toUpperCase();
    for (let i = 0; i < group.lines.length; i += 1) {
      if (remaining[i] <= 0) continue;
      const line = group.lines[i];
      unposted.push({
        id: `145h:${workOrder}:${line.lineId.trim()}`,
        workOrder,
        product,
        lineId: line.lineId,
        documentAt: line.documentAt,
        quantity: remaining[i]
      });
    }
  }
  return unposted;
}
function isReviewHold(lot) {
  return lot.stage === "on-hold" && lot.cpmBalanceReview;
}
function productionHolds(seed) {
  const held = /* @__PURE__ */ new Map();
  for (const lot of seed.wipLots ?? []) {
    if (isReviewHold(lot)) held.set(lot.sourceHistoryEntryId, (held.get(lot.sourceHistoryEntryId) ?? 0) + lot.availableQuantity);
  }
  return held;
}
function reserve(rows, quantity2, capacity, result) {
  for (const row of rows) {
    const take = Math.min(quantity2, Math.max(0, capacity(row)));
    if (take > 0) result.set(row.id, take);
    quantity2 -= take;
    if (!quantity2) break;
  }
}
function shipmentStock(seed, snapshot) {
  const rows = [];
  const byEntry = /* @__PURE__ */ new Map(), byLot = /* @__PURE__ */ new Map();
  const result = { rows, byEntry, byLot };
  if (!snapshot && !seed.shipmentEvidence?.length) return result;
  const groups = receiptGroups(seed, snapshot);
  const targets = new Set([...groups.values()].map((g) => g.workOrder));
  const history = indexRows((seed.productionHistory ?? []).filter((h) => targets.has(h.workOrder?.trim())));
  const lots = indexRows((seed.wipLots ?? []).filter((l) => targets.has(l.workOrder?.trim())));
  const held = productionHolds(seed);
  const usable = (h) => Math.max(0, h.completedQuantity - (held.get(h.id) ?? 0));
  for (const group of groups.values()) {
    const key = keyOf(group);
    const saved = history.get(key) ?? [];
    const entries = saved.filter((h) => h.inventoryStatus === "semi-finished");
    const delivered = saved.filter((h) => h.inventoryStatus === "delivered");
    const linked = lots.get(key) ?? [];
    const active = linked.filter((l) => l.availableQuantity > 0 && l.stage !== "delivered" && l.stage !== "scrapped").sort((a, b) => Number(b.stage === "delivery-ready") - Number(a.stage === "delivery-ready") || a.readyAt - b.readyAt);
    const open = active.reduce((n, l) => n + l.availableQuantity, 0);
    const available = entries.reduce((n, h) => n + usable(h), 0);
    const posted = Math.max(delivered.reduce((n, h) => n + h.completedQuantity, 0), linked.reduce((n, l) => n + l.deliveredQuantity, 0));
    const total = group.lines.reduce((n, d) => n + d.quantity, 0);
    const shares = group.lines.map((doc) => packageShare(seed, doc));
    const own = shares.reduce((n, q) => n + (q ?? 0), 0);
    const pending = Math.max(0, own - posted);
    const excluded = pending && open && pending >= open ? available : Math.min(available, pending);
    let reason = "";
    if (group.review || shares.some((q) => q == null)) reason = "Evrak veya paket pay\u0131 do\u011Frulanamad\u0131.";
    else if (saved.some((h) => h.inventoryStatus === "voided") && !posted && !open) reason = "Ar\u015Fiv kayd\u0131 iptal edilmi\u015F.";
    else if (pending > open && (entries.length || open)) reason = "Sevk a\xE7\u0131k miktar\u0131 a\u015F\u0131yor. Paket pay\u0131n\u0131 kontrol edin.";
    else if (posted > own) reason = "Kay\u0131tl\u0131 teslim sevk miktar\u0131n\u0131 a\u015F\u0131yor.";
    else if (pending && entries.length) reason = "Sevk hen\xFCz stok kayd\u0131na i\u015Flenmedi.";
    const gap = Math.max(0, ...entries.concat(delivered).map((h) => h.cpmUnexplainedQuantity ?? 0));
    if (gap > 0) {
      const excess = pending > open ? ` Sevk fark\u0131 ${pending - open} adet.` : "";
      reason = `Nedeni bilinmeyen fark ${gap} adet.${excess} ${reason}`.trim();
    }
    reserve(entries, excluded, usable, byEntry);
    reserve(active.filter((l) => !isReviewHold(l)), pending, (l) => l.availableQuantity, byLot);
    rows.push({ ...group, open, total, posted, excluded, reason, available: available - excluded });
  }
  return result;
}

// lib/daily-demand.ts
function assertFilterMonthlyPlan(plan, known) {
  const twelve = (values) => Array.isArray(values) && values.length === 12;
  if (!Number.isInteger(plan.year) || plan.year < 2e3 || plan.year > 2100 || !twelve(plan.workingDays) || plan.workingDays.some((days) => !(days >= 0 && days <= 31) || days * 2 % 1 !== 0)) throw new Error("\xC7al\u0131\u015Fma G\xFCnleri: y\u0131l veya ayl\u0131k i\u015F g\xFCn\xFC ge\xE7ersiz.");
  if (plan.months !== void 0) {
    if (!twelve(plan.months) || plan.months.some((month) => typeof month !== "string" || !/^\d{4}-(0[1-9]|1[0-2])$/.test(month))) {
      throw new Error("\xC7al\u0131\u015Fma G\xFCnleri: ay ba\u015Fl\u0131klar\u0131 ge\xE7ersiz.");
    }
    const startYear = Number(plan.months[0].slice(0, 4)), startMonth = Number(plan.months[0].slice(5, 7));
    if (startYear !== plan.year || startYear < 2e3 || startYear > 2100) throw new Error("\xC7al\u0131\u015Fma G\xFCnleri: ay ba\u015Fl\u0131\u011F\u0131 y\u0131l\u0131 ge\xE7ersiz.");
    for (let i = 0; i < 12; i++) {
      const total = startYear * 12 + (startMonth - 1) + i;
      const expected = `${String(Math.floor(total / 12)).padStart(4, "0")}-${String(total % 12 + 1).padStart(2, "0")}`;
      if (plan.months[i] !== expected || Math.floor(total / 12) > 2100) throw new Error("\xC7al\u0131\u015Fma G\xFCnleri: aylar ard\u0131\u015F\u0131k 12 ay olmal\u0131d\u0131r.");
    }
  }
  if (!Array.isArray(plan.rows) || !plan.rows.length || plan.rows.length > 60) throw new Error("\xC7al\u0131\u015Fma G\xFCnleri: \xFCr\xFCn sat\u0131r\u0131 bulunamad\u0131.");
  for (const row of plan.rows) {
    if (!known.has(row.product) || !["internal", "external"].includes(row.kind) || !twelve(row.quantities) || row.quantities.some((n) => !Number.isSafeInteger(n) || n < 0)) throw new Error(`\xC7al\u0131\u015Fma G\xFCnleri: ${row.label || "sat\u0131r"} \xFCr\xFCn\xFC, t\xFCr\xFC veya ayl\u0131k adedi ge\xE7ersiz.`);
  }
}

// lib/filter-monthly-demand.ts
var FILTER_315 = "F.00V.P01.315";
function filterMonthlyMonths(plan) {
  if (Array.isArray(plan.months) && plan.months.length === 12) return plan.months;
  return Array.from({ length: 12 }, (_, index) => `${plan.year}-${String(index + 1).padStart(2, "0")}`);
}
function filterMonthlyDateBounds(months) {
  const firstMonth = months[0];
  const lastMonth = months[months.length - 1];
  const lastYear = Number(lastMonth.slice(0, 4));
  const lastMonthNum = Number(lastMonth.slice(5, 7));
  const lastDay = new Date(Date.UTC(lastYear, lastMonthNum, 0)).toISOString().slice(0, 10);
  return { first: `${firstMonth}-01`, last: lastDay };
}
var FILTER_EXPECTED_GOOD_PERCENT = { "F.00V.P01.309": 96, [FILTER_315]: 96 };
var integer = (n) => Number.isSafeInteger(n) && n >= 0;
var dateValid = (s) => typeof s === "string" && /^\d{4}-\d{2}-\d{2}$/.test(s) && Number.isFinite(Date.parse(s)) && new Date(s).toISOString().slice(0, 10) === s;
var serial = (s) => (Date.parse(`${s}T00:00:00Z`) - Date.UTC(1899, 11, 30)) / 864e5;
var iso = (n) => new Date(Date.UTC(1899, 11, 30) + n * 864e5).toISOString().slice(0, 10);
function filterGoodPieces(product, physical) {
  if (!integer(physical)) throw new Error("Fiziksel adet ge\xE7ersiz.");
  const percent = FILTER_EXPECTED_GOOD_PERCENT[product];
  return percent === void 0 ? physical : Number(BigInt(physical) * BigInt(percent) / BigInt(100));
}
var FILTER_MONTHLY_RULES = [
  { product: "F.00V.C15.100", label: "C100-DRS", inputs: ["501-RBTR", "003-RBCD"], percent: 103, unit: 15e3, output: 15e3 },
  { product: "F.00V.C15.002", label: "002-DRS", inputs: ["001-RBCD", "001-NaP", "001-CtP"], percent: 104, unit: 1e3, output: 1e3 },
  { product: "2.433.084.081", label: "081-DRS", inputs: ["481-HoP", "481-CtP/NaP", "424-HoP/CtP"], percent: 104, unit: 1e3, output: 1100 }
];
function defaultFilterMonthlyFormula(product) {
  const rule = FILTER_MONTHLY_RULES.find((item) => item.product === product);
  return rule ? { percent: rule.percent, unit: rule.unit, output: rule.output } : void 0;
}
function formatFilterMonthlyRule(formula) {
  return `ceil(sum \xD7 ${formula.percent}/100 \xF7 ${formula.unit}) \xD7 ${formula.output}`;
}
function computeFilterMonthlyFormulaQuantities(row) {
  const defaultRule = defaultFilterMonthlyFormula(row.product);
  if (row.inputs.some((input) => input.quantities.length !== 12 || input.quantities.some((n) => !integer(n)))) {
    throw new Error("Kaynak adet tam say\u0131 ve s\u0131f\u0131r veya daha b\xFCy\xFCk olmal\u0131d\u0131r.");
  }
  if (!defaultRule) return [...row.inputs[0].quantities];
  const formula = row.formula ?? defaultRule;
  if (!integer(formula.percent) || formula.percent < 1 || formula.percent > 1e3 || !integer(formula.unit) || formula.unit < 1 || !integer(formula.output) || formula.output < 1) {
    throw new Error("Form\xFCl parametreleri ge\xE7ersiz: katsay\u0131 %1\u20131000, b\xF6len ve \xE7arpan pozitif tam say\u0131 olmal\u0131d\u0131r.");
  }
  const quantities = Array.from({ length: 12 }, (_, month) => {
    const total = row.inputs.reduce((sum, input) => sum + BigInt(input.quantities[month]), BigInt(0));
    return Number((total * BigInt(formula.percent) + BigInt(100 * formula.unit - 1)) / BigInt(100 * formula.unit) * BigInt(formula.output));
  });
  if (quantities.some((n) => !integer(n))) throw new Error("Hesaplanan adet g\xFCvenli s\u0131n\u0131r\u0131 a\u015F\u0131yor.");
  return quantities;
}
function recalculateFilterMonthlyRows(rows) {
  return rows.map((row) => {
    const defaultRule = defaultFilterMonthlyFormula(row.product);
    const formulaQuantities = computeFilterMonthlyFormulaQuantities(row);
    if (!defaultRule) return { ...row, quantities: formulaQuantities };
    const overrides = row.manualOverrides;
    if (overrides !== void 0) {
      if (!Array.isArray(overrides) || overrides.length !== 12 || overrides.some((value) => value !== null && !integer(value))) {
        throw new Error("Elle girilen ayl\u0131k adet tam say\u0131 ve s\u0131f\u0131r veya daha b\xFCy\xFCk olmal\u0131d\u0131r.");
      }
    }
    const effectiveFormula = row.formula ?? defaultRule;
    const isDefaultFormula = effectiveFormula.percent === defaultRule.percent && effectiveFormula.unit === defaultRule.unit && effectiveFormula.output === defaultRule.output;
    const hasOverride = Boolean(overrides?.some((value) => value !== null));
    const quantities = formulaQuantities.map((value, month) => overrides?.[month] != null ? overrides[month] : value);
    const nextRow = {
      ...row,
      rule: formatFilterMonthlyRule(effectiveFormula),
      quantities
    };
    if (isDefaultFormula) delete nextRow.formula;
    else nextRow.formula = { ...effectiveFormula };
    if (hasOverride) nextRow.manualOverrides = [...overrides];
    else delete nextRow.manualOverrides;
    return nextRow;
  });
}
function promoteFilterMonthlyEvidence(seed) {
  if (seed.productionArea !== "cubuk-filtre") return;
  const monthly = seed.monthlyCustomerDemand;
  if (!seed.filterInitialStockSetup && monthly?.stockReconciliation) seed.filterInitialStockSetup = structuredClone({ ...monthly.stockReconciliation, sourceRows: monthly.stockReconciliation.sourceRows ?? monthly.openingStock?.rows });
  const baseline = monthly?.deliveryBaseline ?? (monthly && seed.orderImport?.shipmentsThrough ? { year: monthly.year, snapshotDate: monthly.snapshotDate, importedAt: monthly.importedAt, shipmentsThrough: seed.orderImport.shipmentsThrough, handovers: monthly.handovers } : seed.filterInitialStockSetup?.deliveryBaseline);
  if (baseline && !seed.filterMonthlyDeliveryBaselines?.some((item) => item.year === baseline.year)) seed.filterMonthlyDeliveryBaselines = [...seed.filterMonthlyDeliveryBaselines ?? [], structuredClone(baseline)];
}
function isCalendarYearFilterMonthly(plan) {
  return !Array.isArray(plan.months) || plan.months.length !== 12 || plan.months[0] === `${plan.year}-01` && plan.months[11] === `${plan.year}-12`;
}
function enumerateFilterMonthlyRange(startDate, endDate, year) {
  if (!dateValid(startDate) || !dateValid(endDate) || startDate > endDate) return null;
  if (year !== void 0 && (startDate < `${year}-01-01` || endDate > `${year + 1}-12-31`)) return null;
  const sy = Number(startDate.slice(0, 4)), sm = Number(startDate.slice(5, 7));
  const ey = Number(endDate.slice(0, 4)), em = Number(endDate.slice(5, 7));
  const count = (ey - sy) * 12 + (em - sm) + 1;
  if (count < 1 || count > 12) return null;
  const months = [];
  let y = sy, m = sm;
  for (let i = 0; i < count; i++) {
    months.push(`${y}-${String(m).padStart(2, "0")}`);
    m += 1;
    if (m > 12) {
      m = 1;
      y += 1;
    }
  }
  return months;
}
function filterDemandDayShifts(seed, date) {
  return machineDayCapacity(seed, { id: "CF-DEMAND", shiftFactor: 2 }, serial(date)).shifts;
}
function buildFilterMonthlyOrders(seed, data) {
  if (seed.productionArea !== "cubuk-filtre" || data.format !== "filter-monthly") throw new Error("Ayl\u0131k dosya yaln\u0131z \xC7ubuk Filtre alan\u0131na uygulanabilir.");
  assertFilterMonthlyPlan(data, new Set(seed.products.map((p) => p.product)));
  const planMonths = filterMonthlyMonths(data);
  const calendarRollover = isCalendarYearFilterMonthly(data);
  const startMonth = data.startDate.slice(0, 7), endMonth = data.endDate.slice(0, 7);
  let activeMonths;
  let allowedYears;
  if (calendarRollover) {
    const ranged = enumerateFilterMonthlyRange(data.startDate, data.endDate, data.year);
    if (![data.startDate, data.endDate, data.snapshotDate].every(dateValid) || !ranged) throw new Error("Ayl\u0131k sipari\u015F tarihlerini ve y\u0131l\u0131 kontrol edin.");
    activeMonths = ranged;
    allowedYears = /* @__PURE__ */ new Set([String(data.year), String(data.year + 1)]);
  } else {
    const { first, last } = filterMonthlyDateBounds(planMonths);
    if (![data.startDate, data.endDate, data.snapshotDate].every(dateValid) || data.startDate > data.endDate || data.startDate < first || data.endDate > last) throw new Error("Ayl\u0131k sipari\u015F tarihlerini ve y\u0131l\u0131 kontrol edin.");
    activeMonths = planMonths.filter((month) => month >= startMonth && month <= endMonth);
    allowedYears = new Set(planMonths.map((month) => month.slice(0, 4)));
  }
  if (!Array.isArray(data.handovers) || data.handovers.length > 720 || !Array.isArray(data.exceptions) || data.exceptions.length > 1e3) throw new Error("Teslimat veya tarihli ihtiya\xE7 listesi ge\xE7ersiz.");
  const products = new Set(data.rows.map((r) => r.product));
  if (products.size !== data.rows.length) throw new Error("Ayl\u0131k \xFCr\xFCn tekrarl\u0131.");
  for (const row of data.rows) {
    if (row.formula !== void 0 || row.manualOverrides !== void 0) {
      if (!defaultFilterMonthlyFormula(row.product)) throw new Error("Form\xFCl veya elle adet yaln\u0131z DRS hesaplanan sat\u0131rlarda kullan\u0131labilir.");
      recalculateFilterMonthlyRows([row]);
    }
  }
  const manualDelivery = Boolean(data.manualDeliveryMode);
  const handovers = /* @__PURE__ */ new Map();
  for (const h of data.handovers) {
    const key = `${h.product}:${h.month}`;
    const validMonth = /^\d{4}-(0[1-9]|1[0-2])$/.test(h.month) && allowedYears.has(h.month.slice(0, 4));
    const futureDisallowed = h.quantity > 0 && h.month > data.snapshotDate.slice(0, 7) && !(manualDelivery && h.month >= startMonth && h.month <= endMonth);
    if (!products.has(h.product) || !validMonth || !integer(h.quantity) || handovers.has(key) || futureDisallowed) throw new Error("Teslim edilen adet, ay veya \xFCr\xFCn ge\xE7ersiz / tekrarl\u0131.");
    handovers.set(key, h.quantity);
  }
  if (data.openingStock) {
    if (!dateValid(data.openingStock.cutoffDate) || !Array.isArray(data.openingStock.rows) || data.openingStock.rows.length > 100) throw new Error("Stok kayna\u011F\u0131 ge\xE7ersiz.");
    const seen = /* @__PURE__ */ new Set();
    for (const row of data.openingStock.rows) {
      if (seen.has(row.product) || !seed.products.some((p) => p.product === row.product) || [row.delivered, row.visual, row.heat, row.milling, row.grinding].some((n) => n !== null && !integer(n))) throw new Error("Stok kayna\u011F\u0131 \xFCr\xFCn / adet ge\xE7ersiz.");
      seen.add(row.product);
    }
  }
  const exceptionKeys = /* @__PURE__ */ new Set();
  for (const e of data.exceptions) {
    const key = `${e.product}:${e.date}`;
    if (!products.has(e.product) || !dateValid(e.date) || e.date < data.startDate || e.date > data.endDate || !integer(e.quantity) || exceptionKeys.has(key)) throw new Error("Tarihli ihtiya\xE7 ge\xE7ersiz / tekrarl\u0131.");
    exceptionKeys.add(key);
  }
  const rows = [];
  const dailyRows = [];
  for (const row of data.rows) for (const month of activeMonths) {
    const m = calendarRollover ? Number(month.slice(5, 7)) - 1 : planMonths.indexOf(month);
    const ordered = row.quantities[m], key = `${row.product}:${month}`;
    if (ordered > 0 && month <= data.snapshotDate.slice(0, 7) && !handovers.has(key)) throw new Error(`${row.label} ${month}: tamamlanan teslimat\u0131 girin; yoksa 0 ile do\u011Frulay\u0131n.`);
    const delivered = handovers.get(key) ?? 0;
    const remaining = Math.max(0, ordered - delivered);
    rows.push({ product: row.product, month, ordered, delivered, remaining });
    const exceptions = data.exceptions.filter((e) => e.product === row.product && e.date.startsWith(month));
    const assigned = exceptions.reduce((s, e) => s + e.quantity, 0);
    if (!integer(assigned) || assigned > remaining) throw new Error(`${row.label} ${month}: tarihli adet ayl\u0131k kalan ihtiyac\u0131 a\u015F\u0131yor.`);
    dailyRows.push(...exceptions.filter((e) => e.quantity > 0));
    const days = [];
    const monthYear = Number(month.slice(0, 4)), monthNum = Number(month.slice(5, 7));
    const end = Math.min(serial(data.endDate), serial(new Date(Date.UTC(monthYear, monthNum, 0)).toISOString().slice(0, 10)));
    for (let day = Math.max(serial(`${month}-01`), serial(data.startDate)); day <= end; day++) {
      const date = iso(day);
      if (exceptions.some((e) => e.date === date)) continue;
      const weight = filterDemandDayShifts(seed, date);
      if (weight > 0) days.push({ date, weight });
    }
    const residual = remaining - assigned, total = days.reduce((s, d) => s + d.weight, 0);
    if (residual > 0 && total === 0) throw new Error(`${row.label} ${month}: kalan ihtiyac\u0131 da\u011F\u0131tacak \xE7al\u0131\u015Fma g\xFCn\xFC yok.`);
    let cumulativeWeight = 0, previous = 0;
    for (const day of days) {
      cumulativeWeight += day.weight;
      const cumulative = Number(BigInt(residual) * BigInt(cumulativeWeight) / BigInt(total));
      const quantity2 = cumulative - previous;
      previous = cumulative;
      if (quantity2 > 0) dailyRows.push({ product: row.product, date: day.date, quantity: quantity2 });
    }
  }
  dailyRows.sort((a, b) => a.date.localeCompare(b.date) || a.product.localeCompare(b.product));
  const orders = [];
  for (const product of products) {
    const days = dailyRows.filter((r) => r.product === product);
    if (!days.length) continue;
    let quantity2 = 0;
    const milestones = days.map((d) => ({ id: `monthly-${product}-${d.date}`, date: d.date, quantity: quantity2 += d.quantity }));
    if (!integer(quantity2)) throw new Error("Y\u0131ll\u0131k ihtiya\xE7 g\xFCvenli adet s\u0131n\u0131r\u0131n\u0131 a\u015F\u0131yor.");
    orders.push({
      id: `monthly-${product}`,
      product,
      sourceRow: data.rows.find((r) => r.product === product).sourceRow,
      quantity: quantity2,
      savedPlanned: 0,
      savedDifference: 0,
      savedMachines: [],
      dueDate: milestones.at(-1).date,
      allowPartial: true,
      partialDeliveryQuantity: 0,
      partialDeliveryDate: "",
      deliveryMilestones: milestones
    });
  }
  return { orders, rows, dailyRows };
}
var PERCENT_SCALE = BigInt(1e8);
function zeroBatchFilter(seed, product) {
  if (seed.productionArea !== "cubuk-filtre" || FILTER_EXPECTED_GOOD_PERCENT[product] !== void 0) return void 0;
  return seed.products.find((item) => item.product === product && item.batchSize === 0);
}
function filterInputFactor(item) {
  const rates = [item.setupScrapPercent ?? 0, item.productionScrapPercent ?? 0];
  if (rates.some((n) => !Number.isFinite(n) || n < 0) || rates[0] + rates[1] >= 100)
    throw new Error("\xC7ubuk Filtre \u0131skarta oranlar\u0131n\u0131 kontrol edin.");
  return PERCENT_SCALE + rates.reduce((sum, rate) => sum + BigInt(Math.round(rate * 1e6)), BigInt(0));
}
function filterSupplyGoodPieces(seed, product, physical, completed = false) {
  return seed.productionArea === "cubuk-filtre" && seed.monthlyCustomerDemand && !completed ? filterGoodPieces(product, physical) : physical;
}
function filterTurningGoodPieces(seed, product, physical) {
  const zero = zeroBatchFilter(seed, product);
  if (!zero) return filterSupplyGoodPieces(seed, product, physical);
  if (!integer(physical)) throw new Error("Fiziksel adet ge\xE7ersiz.");
  return Number(BigInt(physical) * PERCENT_SCALE / filterInputFactor(zero));
}
function filterCommittedSupply(seed, batches) {
  const rows = [];
  const { byEntry, byLot } = shipmentStock(seed);
  if (!seed.customerDemand) for (const [product, quantity2] of Object.entries(seed.openingStock ?? {})) rows.push({ id: `opening:${product}`, product, quantity: quantity2, completed: true });
  for (const [index, row] of (seed.processStockSettings?.opening ?? []).entries()) rows.push({ id: `stock:${index}`, product: row.product, quantity: row.quantity, completed: row.groupId === "warehouse" });
  for (const machine of seed.machines) if (machine.currentJob.quantity > 0) rows.push({ id: `current:${machine.id}`, product: machine.currentJob.product, quantity: machine.currentJob.quantity, chargeId: machine.currentJob.sharedCharge?.id });
  for (const entry of seed.productionHistory ?? []) if ((entry.inventoryStatus ?? "semi-finished") === "semi-finished") {
    const lots = (seed.wipLots ?? []).filter((lot) => lot.sourceHistoryEntryId === entry.id && lot.availableQuantity > 0 && !["delivered", "scrapped"].includes(lot.stage));
    const linked = lots.reduce((sum, lot) => sum + lot.availableQuantity, 0);
    if (linked > entry.completedQuantity) throw new Error(`${entry.product}: \u015Farj ve ar\u015Fiv miktarlar\u0131 uzla\u015Fm\u0131yor.`);
    let excluded = byEntry.get(entry.id) ?? 0;
    for (const lot of lots) {
      const dispatched = byLot.get(lot.id) ?? 0;
      excluded -= dispatched;
      rows.push({ id: `wip:${lot.id}`, product: lot.product, quantity: lot.availableQuantity - dispatched, completed: lot.stage === "delivery-ready", chargeId: lot.sharedCharge?.id });
    }
    const remainder = entry.completedQuantity - linked - Math.max(0, excluded);
    if (remainder > 0) rows.push({ id: `history:${entry.id}`, product: entry.product, quantity: remainder, chargeId: entry.sharedCharge?.id });
  }
  for (const batch of batches) if (batch.status === "planned" && batch.quantity > 0) rows.push({ id: `batch:${batch.id}`, product: batch.product, quantity: batch.quantity, chargeId: batch.sharedCharge?.id, planned: true });
  const cumulative = /* @__PURE__ */ new Map();
  return rows.sort((a, b) => Number(Boolean(a.planned)) - Number(Boolean(b.planned)) || a.id.localeCompare(b.id)).map((row) => {
    const turning = row.planned || row.id.startsWith("current:");
    const pooled = turning && zeroBatchFilter(seed, row.product);
    const forecast = turning ? filterTurningGoodPieces : filterSupplyGoodPieces;
    if (!pooled && !row.chargeId || row.completed) return { ...row, quantity: filterSupplyGoodPieces(seed, row.product, row.quantity, row.completed) };
    const key = pooled ? row.product : `${row.product}:${row.chargeId}`, before = cumulative.get(key) ?? 0, after = before + row.quantity;
    cumulative.set(key, after);
    return { ...row, quantity: forecast(seed, row.product, after) - forecast(seed, row.product, before) };
  });
}
function indexFilterSupply(seed, batches) {
  const byId = /* @__PURE__ */ new Map();
  const byProduct = /* @__PURE__ */ new Map();
  for (const row of filterCommittedSupply(seed, batches)) {
    byId.set(row.id, row.quantity);
    const code2 = row.product.toUpperCase();
    const totals = byProduct.get(code2) ?? { existing: 0, planned: 0 };
    if (row.planned) totals.planned += row.quantity;
    else totals.existing += row.quantity;
    byProduct.set(code2, totals);
  }
  return { byId, byProduct };
}
function filterHistoryGoodPieces(seed, entry) {
  if (seed.productionArea !== "cubuk-filtre" || !seed.monthlyCustomerDemand) return entry.completedQuantity;
  const lots = (seed.wipLots ?? []).filter((l) => l.sourceHistoryEntryId === entry.id && l.availableQuantity > 0 && !["delivered", "scrapped"].includes(l.stage));
  const linked = lots.reduce((s, l) => s + l.availableQuantity, 0);
  if (linked > entry.completedQuantity) throw new Error(`${entry.product}: \u015Farj ve ar\u015Fiv miktarlar\u0131 uzla\u015Fm\u0131yor.`);
  return lots.reduce((s, l) => s + filterSupplyGoodPieces(seed, l.product, l.availableQuantity, l.stage === "delivery-ready"), 0) + filterSupplyGoodPieces(seed, entry.product, entry.completedQuantity - linked);
}

// data/product-weights.json
var product_weights_default = {
  sourceFile: "Delme ve C\u0327apak alma Parametre bilgileri (2).xlsx",
  sourceSheet: "\xDCR\xDCN A\u011EIRLIKLARI",
  sha256: "f62457050fd305059909aa34c0704ee7f9397f493c0a612e7d3861484c8800e9",
  unit: "Gram",
  rows: [
    {
      product: "R902200287",
      productName: "A2 CENTER PIN",
      materialCode: "Z170004",
      materialName: "[31CrMoV9V+SH+E] [\xD817,2mm] [3000mm] [DIN]",
      grams: 74.45,
      sourceRow: 619
    },
    {
      product: "R902375400",
      productName: "A2 CENTER PIN",
      materialCode: "Z170010",
      materialName: "[31CrMoV9] [\xD825,5mm] [3000mm] [DIN]",
      grams: 380.63,
      sourceRow: 640
    },
    {
      product: "R902719052",
      productName: "A2 CENTER PIN",
      materialCode: "Z170004",
      materialName: "[31CrMoV9V+SH+E] [\xD817,2mm] [3000mm] [DIN]",
      grams: 74.45,
      sourceRow: 580
    },
    {
      product: "R902719076",
      productName: "A2 CENTER PIN",
      materialCode: "Z170007",
      materialName: "[31CrMoV9+QT] [\xD814,2mm] [3000mm] [DIN]",
      grams: 43.15,
      sourceRow: 575
    },
    {
      product: "R902719738",
      productName: "A2 CENTER PIN",
      materialCode: "Z170008",
      materialName: "[31CrMoV9+QT] [\xD819,8mm] [3000mm] [DIN]",
      grams: 80.45,
      sourceRow: 584
    },
    {
      product: "R902719739",
      productName: "A2 CENTER PIN",
      materialCode: "Z170009",
      materialName: "[31CrMoV9+QT] [\xD820,7mm] [3000mm] [DIN]",
      grams: 228.91,
      sourceRow: 566
    },
    {
      product: "R902719740",
      productName: "A2 CENTER PIN",
      materialCode: "Z170010",
      materialName: "[31CrMoV9] [\xD825,5mm] [3000mm] [DIN]",
      grams: 402.33,
      sourceRow: 587
    },
    {
      product: "R902719741",
      productName: "A2 CENTER PIN",
      materialCode: "Z170011",
      materialName: "[31CrMoV9+QT] [\xD827mm] [3000mm] [DIN]",
      grams: 504.17,
      sourceRow: 588
    },
    {
      product: "R902719742",
      productName: "A2 CENTER PIN",
      materialCode: "Z170012",
      materialName: "[31CrMoV9+QT] [\xD830mm] [3000mm] [DIN]",
      grams: 697.93,
      sourceRow: 595
    },
    {
      product: "R902719743",
      productName: "A2 CENTER PIN",
      materialCode: "Z170007",
      materialName: "[31CrMoV9+QT] [\xD814,2mm] [3000mm] [DIN]",
      grams: 75.13,
      sourceRow: 576
    },
    {
      product: "R902719762",
      productName: "A2 CENTER PIN",
      materialCode: "Z170007",
      materialName: "[31CrMoV9+QT] [\xD814,2mm] [3000mm] [DIN]",
      grams: 71.42,
      sourceRow: 577
    },
    {
      product: "R902719763",
      productName: "A2 CENTER PIN",
      materialCode: "Z170004",
      materialName: "[31CrMoV9V+SH+E] [\xD817,2mm] [3000mm] [DIN]",
      grams: 70.35,
      sourceRow: 581
    },
    {
      product: "R902719764",
      productName: "A2 CENTER PIN",
      materialCode: "Z170008",
      materialName: "[31CrMoV9+QT] [\xD819,8mm] [3000mm] [DIN]",
      grams: 77.95,
      sourceRow: 585
    },
    {
      product: "R902719765",
      productName: "A2 CENTER PIN",
      materialCode: "Z170009",
      materialName: "[31CrMoV9+QT] [\xD820,7mm] [3000mm] [DIN]",
      grams: 228.91,
      sourceRow: 568
    },
    {
      product: "R902719766",
      productName: "A2 CENTER PIN",
      materialCode: "Z170010",
      materialName: "[31CrMoV9] [\xD825,5mm] [3000mm] [DIN]",
      grams: 378.84,
      sourceRow: 569
    },
    {
      product: "R902719767",
      productName: "A2 CENTER PIN",
      materialCode: "Z170011",
      materialName: "[31CrMoV9+QT] [\xD827mm] [3000mm] [DIN]",
      grams: 477.84,
      sourceRow: 571
    },
    {
      product: "R902719768",
      productName: "A2 CENTER PIN",
      materialCode: "Z170012",
      materialName: "[31CrMoV9+QT] [\xD830mm] [3000mm] [DIN]",
      grams: 662.66,
      sourceRow: 594
    },
    {
      product: "R902719812",
      productName: "P\u0130STON",
      materialCode: "Z170007",
      materialName: "[31CrMoV9+QT] [\xD814,2mm] [3000mm] [DIN]",
      grams: 37.09,
      sourceRow: 578
    },
    {
      product: "R902725682",
      productName: "A2 CENTER PIN",
      materialCode: "Z170007",
      materialName: "[31CrMoV9+QT] [\xD814,2mm] [3000mm] [DIN]",
      grams: 45.13,
      sourceRow: 579
    },
    {
      product: "R902729695",
      productName: "A2 CENTER PIN",
      materialCode: "Z170010",
      materialName: "[31CrMoV9] [\xD825,5mm] [3000mm] [DIN]",
      grams: 402.33,
      sourceRow: 567
    },
    {
      product: "R902729941",
      productName: "A2 CENTER PIN",
      materialCode: "Z170011",
      materialName: "[31CrMoV9+QT] [\xD827mm] [3000mm] [DIN]",
      grams: 504.17,
      sourceRow: 590
    },
    {
      product: "R902744004",
      productName: "A2 CENTER PIN",
      materialCode: "Z170012",
      materialName: "[31CrMoV9+QT] [\xD830mm] [3000mm] [DIN]",
      grams: 697.93,
      sourceRow: 593
    },
    {
      product: "R902745116",
      productName: "P\u0130STON",
      materialCode: "Z170008",
      materialName: "[31CrMoV9+QT] [\xD819,8mm] [3000mm] [DIN]",
      grams: 181,
      sourceRow: 363
    },
    {
      product: "R902745117",
      productName: "P\u0130STON",
      materialCode: "Z170010",
      materialName: "[31CrMoV9] [\xD825,5mm] [3000mm] [DIN]",
      grams: 340,
      sourceRow: 366
    },
    {
      product: "R902745119",
      productName: "P\u0130STON",
      materialCode: "Z170009",
      materialName: "[31CrMoV9+QT] [\xD820,7mm] [3000mm] [DIN]",
      grams: 222,
      sourceRow: 374
    },
    {
      product: "R902745121",
      productName: "P\u0130STON",
      materialCode: "Z170009",
      materialName: "[31CrMoV9+QT] [\xD820,7mm] [3000mm] [DIN]",
      grams: 204,
      sourceRow: 375
    },
    {
      product: "R902745123",
      productName: "P\u0130STON",
      materialCode: "Z170010",
      materialName: "[31CrMoV9] [\xD825,5mm] [3000mm] [DIN]",
      grams: 380,
      sourceRow: 376
    },
    {
      product: "R902745127",
      productName: "P\u0130STON",
      materialCode: "Z170007",
      materialName: "[31CrMoV9+QT] [\xD814,2mm] [3000mm] [DIN]",
      grams: 67,
      sourceRow: 377
    },
    {
      product: "R902745129",
      productName: "P\u0130STON",
      materialCode: "Z170007",
      materialName: "[31CrMoV9+QT] [\xD814,2mm] [3000mm] [DIN]",
      grams: 67,
      sourceRow: 379
    },
    {
      product: "R902745131",
      productName: "P\u0130STON",
      materialCode: "Z170007",
      materialName: "[31CrMoV9+QT] [\xD814,2mm] [3000mm] [DIN]",
      grams: 67,
      sourceRow: 378
    },
    {
      product: "R902745133",
      productName: "P\u0130STON",
      materialCode: "Z170004",
      materialName: "[31CrMoV9V+SH+E] [\xD817,2mm] [3000mm] [DIN]",
      grams: 121,
      sourceRow: 380
    },
    {
      product: "R902745135",
      productName: "P\u0130STON",
      materialCode: "Z170004",
      materialName: "[31CrMoV9V+SH+E] [\xD817,2mm] [3000mm] [DIN]",
      grams: 121,
      sourceRow: 381
    },
    {
      product: "R902745138",
      productName: "P\u0130STON",
      materialCode: "Z170004",
      materialName: "[31CrMoV9V+SH+E] [\xD817,2mm] [3000mm] [DIN]",
      grams: 121,
      sourceRow: 382
    },
    {
      product: "R902745143",
      productName: "P\u0130STON",
      materialCode: "Z170011",
      materialName: "[31CrMoV9+QT] [\xD827mm] [3000mm] [DIN]",
      grams: 461.76,
      sourceRow: 383
    },
    {
      product: "R902745145",
      productName: "P\u0130STON",
      materialCode: "Z170011",
      materialName: "[31CrMoV9+QT] [\xD827mm] [3000mm] [DIN]",
      grams: 461.76,
      sourceRow: 384
    },
    {
      product: "R902745147",
      productName: "P\u0130STON",
      materialCode: "Z170012",
      materialName: "[31CrMoV9+QT] [\xD830mm] [3000mm] [DIN]",
      grams: 651,
      sourceRow: 385
    },
    {
      product: "R902745149",
      productName: "P\u0130STON",
      materialCode: "Z170012",
      materialName: "[31CrMoV9+QT] [\xD830mm] [3000mm] [DIN]",
      grams: 651,
      sourceRow: 386
    },
    {
      product: "R902745161",
      productName: "P\u0130STON( CLUSTER 2)",
      materialCode: "Z170016",
      materialName: "[31CrMoV9+QT] [\xD823mm] [3000mm] [DIN]",
      grams: 266,
      sourceRow: 389
    },
    {
      product: "R902745163",
      productName: "P\u0130STON( CLUSTER 1)",
      materialCode: "Z170010",
      materialName: "[31CrMoV9] [\xD825,5mm] [3000mm] [DIN]",
      grams: 360,
      sourceRow: 390
    },
    {
      product: "R902745165",
      productName: "P\u0130STON( CLUSTER 1)",
      materialCode: "Z170010",
      materialName: "[31CrMoV9] [\xD825,5mm] [3000mm] [DIN]",
      grams: 360,
      sourceRow: 391
    },
    {
      product: "R902745167",
      productName: "P\u0130STON( CLUSTER 1)",
      materialCode: "Z170010",
      materialName: "[31CrMoV9] [\xD825,5mm] [3000mm] [DIN]",
      grams: 360,
      sourceRow: 392
    },
    {
      product: "R902745169",
      productName: "P\u0130STON( CLUSTER 2)",
      materialCode: "Z170016",
      materialName: "[31CrMoV9+QT] [\xD823mm] [3000mm] [DIN]",
      grams: 260,
      sourceRow: 393
    },
    {
      product: "R902747620",
      productName: "P\u0130STON( CLUSTER 2)",
      materialCode: "Z170016",
      materialName: "[31CrMoV9+QT] [\xD823mm] [3000mm] [DIN]",
      grams: 266,
      sourceRow: 387
    },
    {
      product: "R902747621",
      productName: "P\u0130STON( CLUSTER 2)",
      materialCode: "Z170016",
      materialName: "[31CrMoV9+QT] [\xD823mm] [3000mm] [DIN]",
      grams: 266,
      sourceRow: 388
    },
    {
      product: "R902747824",
      productName: "A2 CENTER PIN",
      materialCode: "Z170011",
      materialName: "[31CrMoV9+QT] [\xD827mm] [3000mm] [DIN]",
      grams: 469,
      sourceRow: 565
    },
    {
      product: "R902748350",
      productName: "A2 CENTER PIN",
      materialCode: "Z170010",
      materialName: "[31CrMoV9] [\xD825,5mm] [3000mm] [DIN]",
      grams: 380.63,
      sourceRow: 589
    },
    {
      product: "R902970039",
      productName: "A2 CENTER PIN",
      materialCode: "Z170011",
      materialName: "[31CrMoV9+QT] [\xD827mm] [3000mm] [DIN]",
      grams: 468.02,
      sourceRow: 570
    },
    {
      product: "R902970233",
      productName: "P\u0130STON( CLUSTER 1)",
      materialCode: "Z170010",
      materialName: "[31CrMoV9] [\xD825,5mm] [3000mm] [DIN]",
      grams: 360,
      sourceRow: 520
    },
    {
      product: "R902970275",
      productName: "P\u0130STON( CLUSTER 4)",
      materialCode: "Z170011",
      materialName: "[31CrMoV9+QT] [\xD827mm] [3000mm] [DIN]",
      grams: 461.76,
      sourceRow: 397
    },
    {
      product: "R902970276",
      productName: "P\u0130STON( CLUSTER 4)",
      materialCode: "Z170011",
      materialName: "[31CrMoV9+QT] [\xD827mm] [3000mm] [DIN]",
      grams: 461.76,
      sourceRow: 398
    },
    {
      product: "R902970277",
      productName: "A2 CENTER PIN",
      materialCode: "Z170012",
      materialName: "[31CrMoV9+QT] [\xD830mm] [3000mm] [DIN]",
      grams: 626.57,
      sourceRow: 591
    },
    {
      product: "R902970513",
      productName: "P\u0130STON( CLUSTER 3)",
      materialCode: "Z170004",
      materialName: "[31CrMoV9V+SH+E] [\xD817,2mm] [3000mm] [DIN]",
      grams: 121,
      sourceRow: 487
    },
    {
      product: "R902970514",
      productName: "P\u0130STON( CLUSTER 3)",
      materialCode: "Z170004",
      materialName: "[31CrMoV9V+SH+E] [\xD817,2mm] [3000mm] [DIN]",
      grams: 121,
      sourceRow: 394
    },
    {
      product: "R902970515",
      productName: "P\u0130STON( CLUSTER 3)",
      materialCode: "Z170004",
      materialName: "[31CrMoV9V+SH+E] [\xD817,2mm] [3000mm] [DIN]",
      grams: 121,
      sourceRow: 395
    },
    {
      product: "R902970516",
      productName: "P\u0130STON( CLUSTER 3)",
      materialCode: "Z170008",
      materialName: "[31CrMoV9+QT] [\xD819,8mm] [3000mm] [DIN]",
      grams: 160,
      sourceRow: 396
    },
    {
      product: "R902970517",
      productName: "P\u0130STON( CLUSTER 3)",
      materialCode: "Z170008",
      materialName: "[31CrMoV9+QT] [\xD819,8mm] [3000mm] [DIN]",
      grams: 158.91,
      sourceRow: 460
    },
    {
      product: "R902970729",
      productName: "A2 CENTER PIN",
      materialCode: "Z170009",
      materialName: "[31CrMoV9+QT] [\xD820,7mm] [3000mm] [DIN]",
      grams: 201.63,
      sourceRow: 586
    },
    {
      product: "R902970862",
      productName: "P\u0130STON ( CLUSTER 6)",
      materialCode: "Z170012",
      materialName: "[31CrMoV9+QT] [\xD830mm] [3000mm] [DIN]",
      grams: 595,
      sourceRow: 547
    },
    {
      product: "R902970863",
      productName: "P\u0130STON ( CLUSTER 6)",
      materialCode: "Z170012",
      materialName: "[31CrMoV9+QT] [\xD830mm] [3000mm] [DIN]",
      grams: 595,
      sourceRow: 548
    },
    {
      product: "R902970964",
      productName: "A2 CENTER PIN",
      materialCode: "Z170018",
      materialName: "\xD8  33,5    31 CRMOV 9V + SH + E",
      grams: 885.4,
      sourceRow: 592
    },
    {
      product: "R902972555",
      productName: "P\u0130STON",
      materialCode: "Z170004",
      materialName: "[31CrMoV9V+SH+E] [\xD817,2mm] [3000mm] [DIN]",
      grams: 65.28,
      sourceRow: 572
    },
    {
      product: "R902972556",
      productName: "P\u0130STON",
      materialCode: "Z170004",
      materialName: "[31CrMoV9V+SH+E] [\xD817,2mm] [3000mm] [DIN]",
      grams: 65.28,
      sourceRow: 573
    },
    {
      product: "R902972557",
      productName: "P\u0130STON",
      materialCode: "Z170004",
      materialName: "[31CrMoV9V+SH+E] [\xD817,2mm] [3000mm] [DIN]",
      grams: 65.28,
      sourceRow: 622
    },
    {
      product: "R902974041",
      productName: "P\u0130STON",
      materialCode: "Z170004",
      materialName: "[31CrMoV9V+SH+E] [\xD817,2mm] [3000mm] [DIN]",
      grams: 111.33,
      sourceRow: 582
    },
    {
      product: "R902974042",
      productName: "A2 CENTER PIN",
      materialCode: "Z170004",
      materialName: "[31CrMoV9V+SH+E] [\xD817,2mm] [3000mm] [DIN]",
      grams: 126.89,
      sourceRow: 583
    }
  ]
};

// lib/product-weights.ts
function initialProductWeights() {
  return structuredClone(product_weights_default.rows);
}

// lib/raw-material-settings.ts
function initialRawMaterialSettings() {
  return { scrapPercent: 2, stockDate: "", stocks: [] };
}

// lib/order-entry.ts
var TIPLER_ORDER_TEMPLATE = [
  { product: "R902745116", quantity: 3840 },
  { product: "R902745117", quantity: 0 },
  { product: "R902745119", quantity: 0 },
  { product: "R902745121", quantity: 5940 },
  { product: "R902745123", quantity: 3960 },
  { product: "R902745127", quantity: 7200 },
  { product: "R902745129", quantity: 0 },
  { product: "R902745131", quantity: 11520 },
  { product: "R902745133", quantity: 0 },
  { product: "R902745135", quantity: 1920 },
  { product: "R902745138", quantity: 1920 },
  { product: "R902747621", quantity: 0 },
  { product: "R902745143", quantity: 7680 },
  { product: "R902745145", quantity: 1920 },
  { product: "R902745147", quantity: 6400 },
  { product: "R902745149", quantity: 0 },
  { product: "R902970275", quantity: 9600 },
  { product: "R902970276", quantity: 5760 },
  { product: "R902745165", quantity: 0 },
  { product: "R902745163", quantity: 1980 },
  { product: "R902745167", quantity: 0 },
  { product: "R902970233", quantity: 0 },
  { product: "R902745169", quantity: 0 },
  { product: "R902747620", quantity: 7920 },
  { product: "R902745161", quantity: 5940 },
  { product: "R902970513", quantity: 1920 },
  { product: "R902970514", quantity: 1920 },
  { product: "R902970515", quantity: 0 },
  { product: "R902970516", quantity: 0 },
  { product: "R902970517", quantity: 0 },
  { product: "R902970862", quantity: 0 },
  { product: "R902970863", quantity: 0 },
  { product: "R902974041", quantity: 0 },
  { product: "R902972555", quantity: 0 },
  { product: "R902972556", quantity: 0 },
  { product: "R902719812", quantity: 4e3 },
  { product: "R902972557", quantity: 0 },
  { product: "R902719052", quantity: 0 },
  { product: "R902719076", quantity: 0 },
  { product: "R902719738", quantity: 0 },
  { product: "R902719739", quantity: 0 },
  { product: "R902719740", quantity: 1920 },
  { product: "R902719741", quantity: 1920 },
  { product: "R902719742", quantity: 0 },
  { product: "R902719743", quantity: 960 },
  { product: "R902719762", quantity: 0 },
  { product: "R902719763", quantity: 0 },
  { product: "R902719764", quantity: 0 },
  { product: "R902719765", quantity: 0 },
  { product: "R902719766", quantity: 0 },
  { product: "R902719767", quantity: 0 },
  { product: "R902719768", quantity: 0 },
  { product: "R902725682", quantity: 960 },
  { product: "R902729695", quantity: 0 },
  { product: "R902729941", quantity: 0 },
  { product: "R902744004", quantity: 0 },
  { product: "R902747824", quantity: 3840 },
  { product: "R902748350", quantity: 1920 },
  { product: "R902970039", quantity: 0 },
  { product: "R902970277", quantity: 0 },
  { product: "R902970729", quantity: 2e3 },
  { product: "R902970964", quantity: 0 },
  { product: "R902974042", quantity: 0 },
  { product: "R902200287", quantity: 0 },
  { product: "R902375400", quantity: 450 }
];
function sortOrdersByCatalog(orders, catalog2 = TIPLER_ORDER_TEMPLATE.map((row) => row.product)) {
  const catalogIndex = new Map(catalog2.map((product, index) => [product.toUpperCase(), index]));
  return [...orders].sort((left, right) => {
    const leftIndex = catalogIndex.get(left.product.toUpperCase()) ?? Number.MAX_SAFE_INTEGER;
    const rightIndex = catalogIndex.get(right.product.toUpperCase()) ?? Number.MAX_SAFE_INTEGER;
    return leftIndex - rightIndex || left.sourceRow - right.sourceRow || left.product.localeCompare(right.product);
  });
}

// lib/customer-order-overrides.ts
function normalizedProduct(value) {
  return value.trim().toUpperCase();
}
function overrideOrder(override, existing, sourceRow) {
  return {
    id: existing?.id ?? `customer-override-${override.product}`,
    sourceRow,
    product: override.product,
    periodId: override.dueDate ? override.dueDate.slice(0, 7) : existing?.periodId,
    quantity: override.quantity,
    savedPlanned: existing?.savedPlanned ?? 0,
    savedDifference: existing?.savedDifference ?? 0,
    savedMachines: existing?.savedMachines ?? [],
    dueDate: override.dueDate,
    allowPartial: false,
    partialDeliveryQuantity: 0,
    partialDeliveryDate: "",
    deliveryMilestones: []
  };
}
function applyCustomerOrderOverrides(baseOrders, overrides = [], catalog2, existingOrders = []) {
  const normalizedCatalog = [...new Set([
    ...catalog2.map(normalizedProduct),
    ...overrides.map((item) => normalizedProduct(item.product))
  ].filter(Boolean))];
  const overrideByProduct = new Map(overrides.map((item) => [normalizedProduct(item.product), item]));
  const existingByProduct = new Map(existingOrders.map((order) => [normalizedProduct(order.product), order]));
  const baseByProduct = new Map(baseOrders.map((order) => [normalizedProduct(order.product), order]));
  const next = [];
  for (const product of normalizedCatalog) {
    const override = overrideByProduct.get(product);
    const base = baseByProduct.get(product);
    if (!override) {
      if (base) next.push(base);
      continue;
    }
    if (override.quantity <= 0) continue;
    const sourceRow = normalizedCatalog.indexOf(product) + 2;
    next.push(overrideOrder(override, base ?? existingByProduct.get(product), sourceRow));
  }
  return sortOrdersByCatalog(next, normalizedCatalog);
}

// lib/weekly-demand.ts
var NET_SHORTAGE_CALCULATION_MODEL = "net-shortage-v1";
function planningWeekLabel(week) {
  return `W${String(week.isoWeek).padStart(2, "0")}.${week.isoYear}`;
}
function resolvePlanningWeekRanges(weeks, ranges) {
  if (!ranges.length) throw new Error("En az bir planlama hafta aral\u0131\u011F\u0131 ekleyin.");
  let previousEndIndex = -1;
  return ranges.map((range, index) => {
    const startIndex = weeks.findIndex((week) => week.id === range.startWeekId);
    const endIndex = weeks.findIndex((week) => week.id === range.endWeekId);
    if (startIndex < 0 || endIndex < 0) throw new Error(`${index + 1}. aral\u0131ktaki ba\u015Flang\u0131\xE7 ve biti\u015F haftas\u0131n\u0131 se\xE7in.`);
    if (startIndex > endIndex) throw new Error(`${index + 1}. aral\u0131\u011F\u0131n ba\u015Flang\u0131\xE7 haftas\u0131 biti\u015F haftas\u0131ndan sonra olamaz.`);
    if (index > 0 && startIndex <= previousEndIndex) throw new Error(`${index + 1}. aral\u0131k \xF6nceki aral\u0131kla \xE7ak\u0131\u015F\u0131yor veya geriye gidiyor.`);
    if (index > 0 && startIndex !== previousEndIndex + 1) throw new Error(`${index + 1}. aral\u0131k \xF6nceki aral\u0131\u011F\u0131n hemen arkas\u0131ndan ba\u015Flamal\u0131d\u0131r.`);
    previousEndIndex = endIndex;
    const firstWeek = weeks[startIndex];
    const lastWeek = weeks[endIndex];
    return {
      ...range,
      startIndex,
      endIndex,
      label: `${planningWeekLabel(firstWeek)}\u2013${planningWeekLabel(lastWeek)}`,
      startDate: firstWeek.weekStart,
      endDate: lastWeek.weekEnd
    };
  });
}
function validMonthId(value) {
  return /^\d{4}-(0[1-9]|1[0-2])$/.test(value);
}
function weekScopeForPlanningMonthRange(weeks, range) {
  if (!validMonthId(range.startMonth) || !validMonthId(range.endMonth)) {
    throw new Error("Planlama ba\u015Flang\u0131\xE7 ve biti\u015F ay\u0131 zorunludur.");
  }
  if (range.startMonth > range.endMonth) {
    throw new Error("Planlama ba\u015Flang\u0131\xE7 ay\u0131 biti\u015F ay\u0131ndan sonra olamaz.");
  }
  const selected = weeks.filter((week) => {
    const deliveryMonth = week.weekEnd.slice(0, 7);
    return deliveryMonth >= range.startMonth && deliveryMonth <= range.endMonth;
  });
  if (!selected.length) {
    throw new Error("Se\xE7ilen ay aral\u0131\u011F\u0131nda Cumartesi termini bulunan m\xFC\u015Fteri haftas\u0131 yok.");
  }
  return {
    startWeekId: selected[0].id,
    endWeekId: selected.at(-1).id
  };
}
function isoDateToUtc(value) {
  const date = /* @__PURE__ */ new Date(`${value}T00:00:00Z`);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value) || !Number.isFinite(date.getTime())) {
    throw new Error(`Ge\xE7ersiz ISO tarih: ${value}`);
  }
  return date;
}
function addUtcDays(value, days) {
  const date = isoDateToUtc(value);
  date.setUTCDate(date.getUTCDate() + days);
  return date.toISOString().slice(0, 10);
}
function normalizeCustomerDemandDataset(dataset) {
  const weeks = dataset.weeks.map((week) => ({
    ...week,
    weekEnd: addUtcDays(week.weekStart, 5)
  }));
  const baselineDueDate = weeks[0] ? addUtcDays(weeks[0].weekStart, -2) : dataset.baselineDueDate;
  const normalizedWeeks = new Map(weeks.map((week) => [week.id, week]));
  const products = dataset.products.map((product) => {
    let cumulativeQuantity = Math.max(0, -Number(product.baselineBalance || 0));
    const priorDemand = cumulativeQuantity;
    const weeklyDemands = product.weeklyDemands.map((week) => {
      const normalizedWeek = normalizedWeeks.get(week.weekId);
      const requiredQuantity = Math.max(0, -Number(week.balance || 0));
      const nextCumulativeQuantity = Math.max(cumulativeQuantity, requiredQuantity);
      const quantity2 = nextCumulativeQuantity - cumulativeQuantity;
      cumulativeQuantity = nextCumulativeQuantity;
      return {
        ...week,
        weekStart: normalizedWeek?.weekStart ?? week.weekStart,
        weekEnd: normalizedWeek?.weekEnd ?? addUtcDays(week.weekStart, 5),
        quantity: quantity2,
        cumulativeQuantity,
        requiredQuantity
      };
    });
    return {
      ...product,
      baselineDueDate,
      priorDemand,
      weeklyDemands,
      totalDemand: cumulativeQuantity
    };
  });
  const weeksWithQuantity = weeks.map((week) => ({
    ...week,
    quantity: products.reduce(
      (sum, product) => sum + (product.weeklyDemands.find((point) => point.weekId === week.id)?.quantity ?? 0),
      0
    )
  }));
  return {
    ...dataset,
    calculationModel: NET_SHORTAGE_CALCULATION_MODEL,
    baselineDueDate,
    weeks: weeksWithQuantity,
    products
  };
}
function normalizedScope(preview, scope) {
  if (!preview.weeks.length) throw new Error("Excel dosyas\u0131nda planlanabilir ISO hafta bulunamad\u0131.");
  const next = scope ?? { startWeekId: preview.weeks[0].id, endWeekId: preview.weeks.at(-1).id };
  const startIndex = preview.weeks.findIndex((week) => week.id === next.startWeekId);
  const endIndex = preview.weeks.findIndex((week) => week.id === next.endWeekId);
  if (startIndex < 0 || endIndex < 0) throw new Error("Se\xE7ilen ISO hafta kapsam\u0131 m\xFC\u015Fteri dosyas\u0131nda bulunamad\u0131.");
  if (startIndex > endIndex) throw new Error("Planlama ba\u015Flang\u0131\xE7 haftas\u0131 biti\u015F haftas\u0131ndan sonra olamaz.");
  return next;
}
function orderForProduct(product, productIndex, startIndex, endIndex, previous, includePriorBacklog = true) {
  const cumulativeDemandBeforeScope = startIndex === 0 ? product.priorDemand : product.weeklyDemands[startIndex - 1]?.cumulativeQuantity ?? product.priorDemand;
  const selectedWeeks = product.weeklyDemands.slice(startIndex, endIndex + 1);
  const deliveryPoints = [];
  let cumulative = 0;
  if (includePriorBacklog && cumulativeDemandBeforeScope > 0) {
    cumulative += cumulativeDemandBeforeScope;
    deliveryPoints.push({
      id: `${product.product}-scope-backlog`,
      quantity: cumulative,
      date: addUtcDays(selectedWeeks[0].weekStart, -2)
    });
  }
  for (const week of selectedWeeks) {
    if (week.quantity <= 0) continue;
    cumulative += week.quantity;
    deliveryPoints.push({
      id: `${product.product}-${week.weekId}`,
      quantity: cumulative,
      date: week.weekEnd
    });
  }
  if (cumulative <= 0) return void 0;
  const finalPoint = deliveryPoints.at(-1);
  const milestones = deliveryPoints.slice(0, -1);
  return {
    id: `confirmed-${product.product}`,
    sourceRow: productIndex + 2,
    product: product.product,
    periodId: finalPoint.date.slice(0, 7),
    quantity: cumulative,
    savedPlanned: previous?.savedPlanned ?? 0,
    savedDifference: previous?.savedDifference ?? 0,
    savedMachines: previous?.savedMachines ?? [],
    dueDate: finalPoint.date,
    allowPartial: milestones.length > 0,
    partialDeliveryQuantity: milestones[0]?.quantity ?? 0,
    partialDeliveryDate: milestones[0]?.date ?? "",
    deliveryMilestones: milestones
  };
}
function weeklyScopeDemandSummary(preview, requestedScope) {
  const scope = normalizedScope(preview, requestedScope);
  const startIndex = preview.weeks.findIndex((week) => week.id === scope.startWeekId);
  const endIndex = preview.weeks.findIndex((week) => week.id === scope.endWeekId);
  return preview.products.reduce((summary, product) => {
    const priorBacklog = startIndex === 0 ? product.priorDemand : product.weeklyDemands[startIndex - 1]?.cumulativeQuantity ?? product.priorDemand;
    const selectedDemand = product.weeklyDemands.slice(startIndex, endIndex + 1).reduce((sum, week) => sum + Math.max(0, week.quantity), 0);
    return {
      priorBacklog: summary.priorBacklog + Math.max(0, priorBacklog),
      selectedDemand: summary.selectedDemand + selectedDemand
    };
  }, { priorBacklog: 0, selectedDemand: 0 });
}
function buildWeeklyPlanningState(preview, existingOrders = [], requestedScope, customerOrderOverrides = [], options = {}) {
  if (preview.format !== "confirmed-overview") throw new Error("M\xFC\u015Fteri sipari\u015F dosyas\u0131 '3. Overview (confirmed)' format\u0131nda de\u011Fil.");
  if (preview.calculationModel !== NET_SHORTAGE_CALCULATION_MODEL) throw new Error("M\xFC\u015Fteri talebi net ihtiya\xE7 modeliyle hesaplanmam\u0131\u015F. Excel\u2019i yeniden do\u011Frulay\u0131n.");
  const scope = normalizedScope(preview, requestedScope);
  const startIndex = preview.weeks.findIndex((week) => week.id === scope.startWeekId);
  const endIndex = preview.weeks.findIndex((week) => week.id === scope.endWeekId);
  const includePriorBacklog = options.includePriorBacklog ?? true;
  const demandSummary = weeklyScopeDemandSummary(preview, scope);
  const existingByProduct = new Map(existingOrders.map((order) => [order.product.toUpperCase(), order]));
  const baseOrders = [];
  preview.products.forEach((product, index) => {
    if (product.weeklyDemands.length !== preview.weeks.length) {
      throw new Error(`${product.product} i\xE7in haftal\u0131k bakiye say\u0131s\u0131 dosya ba\u015Fl\u0131klar\u0131yla e\u015Fle\u015Fmiyor.`);
    }
    const order = orderForProduct(
      product,
      index,
      startIndex,
      endIndex,
      existingByProduct.get(product.product.toUpperCase()),
      includePriorBacklog
    );
    if (order) baseOrders.push(order);
  });
  const orderCatalog = [...new Set([
    ...preview.products.map((product) => product.product),
    ...customerOrderOverrides.map((override) => override.product.trim().toUpperCase())
  ].filter(Boolean))];
  const orders = applyCustomerOrderOverrides(baseOrders, customerOrderOverrides, orderCatalog, existingOrders);
  const selectedEnd = preview.weeks[endIndex].weekEnd;
  const dataset = {
    format: "confirmed-overview",
    calculationModel: NET_SHORTAGE_CALCULATION_MODEL,
    sourceFile: preview.fileName,
    sheetName: preview.sheetName,
    snapshotDate: preview.snapshotDate,
    baselineLabel: preview.baselineLabel,
    baselineDueDate: preview.baselineDueDate,
    weeks: preview.weeks,
    products: preview.products,
    activeScope: scope,
    importedAt: (/* @__PURE__ */ new Date()).toISOString()
  };
  const totalDemand = orders.reduce((sum, order) => sum + order.quantity, 0);
  return {
    dataset,
    orders,
    orderCatalog,
    planEndDate: addUtcDays(selectedEnd, 28),
    summary: {
      orderCount: orders.length,
      totalDemand,
      priorBacklog: demandSummary.priorBacklog,
      selectedDemand: demandSummary.selectedDemand,
      includedPriorBacklog: includePriorBacklog
    }
  };
}
function previewFromDataset(dataset) {
  const normalized = normalizeCustomerDemandDataset(dataset);
  const totalQuantity = normalized.products.reduce((sum, product) => sum + product.totalDemand, 0);
  const firstWeekRequirement = normalized.products.reduce(
    (sum, product) => sum + (product.weeklyDemands[0]?.cumulativeQuantity ?? product.priorDemand),
    0
  );
  return {
    format: "confirmed-overview",
    calculationModel: NET_SHORTAGE_CALCULATION_MODEL,
    fileName: normalized.sourceFile,
    sheetName: normalized.sheetName,
    snapshotDate: normalized.snapshotDate,
    baselineLabel: normalized.baselineLabel,
    baselineDueDate: normalized.baselineDueDate,
    weeks: normalized.weeks,
    products: normalized.products,
    rows: normalized.products.map((product) => ({ product: product.product, quantity: product.totalDemand })),
    summary: {
      productCount: normalized.products.length,
      orderCount: normalized.products.filter((product) => product.totalDemand > 0).length,
      totalQuantity,
      openingStock: normalized.products.reduce((sum, product) => sum + product.availableQuantity, 0),
      priorDemand: normalized.products.reduce((sum, product) => sum + product.priorDemand, 0),
      firstWeekRequirement,
      lastWeekRequirement: totalQuantity,
      weekCount: normalized.weeks.length,
      firstWeek: normalized.weeks[0]?.id ?? "",
      lastWeek: normalized.weeks.at(-1)?.id ?? "",
      ignoredBlankRows: 0
    }
  };
}

// lib/planning-state.ts
var CURRENT_PLANNING_SCHEMA_VERSION = 22;
var CUSTOMER_DEMAND_PLAN_RESET_VERSION = 8;
var OPERATIONAL_AVAILABILITY_VERSION = 10;
var PRODUCT_FAMILY_SETUP_VERSION = 12;
var PROCESS_MASTER_DATA_VERSION = 13;
var WIP_LEDGER_VERSION = 14;
var PROCESS_RESOURCE_CONFIGURATION_VERSION = 16;
var DRILLING_TRANSFER_FLOW_VERSION = 18;
var FACTORY_ROUTE_CALENDAR_VERSION = 19;
var DOOSAN_ALTERNATIVE_CONFIGURATION_VERSION = 20;
var LEGACY_ORDER_PERIOD = "2026-08";
var periodPattern = /^(\d{4})-(0[1-9]|1[0-2])$/;
function previousSaturdayIfSunday(value) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return value;
  const date = /* @__PURE__ */ new Date(`${value}T00:00:00Z`);
  if (Number.isNaN(date.getTime()) || date.getUTCDay() !== 0) return value;
  date.setUTCDate(date.getUTCDate() - 1);
  return date.toISOString().slice(0, 10);
}
function inputDateToSerial(value) {
  return value ? (Date.parse(`${value}T00:00:00Z`) - Date.UTC(1899, 11, 30)) / 864e5 : 0;
}
function isPeriodId(value) {
  return typeof value === "string" && periodPattern.test(value);
}
function periodIndex(periodId) {
  if (!isPeriodId(periodId)) throw new Error(`Ge\xE7ersiz d\xF6nem: ${String(periodId)}`);
  const [year, month] = periodId.split("-").map(Number);
  return year * 12 + month - 1;
}
function periodFromIndex(index) {
  if (!Number.isInteger(index) || index < 0) throw new Error(`Ge\xE7ersiz d\xF6nem indeksi: ${index}`);
  const year = Math.floor(index / 12);
  const month = index % 12 + 1;
  return `${year}-${String(month).padStart(2, "0")}`;
}
function periodRange(scope) {
  const start = periodIndex(scope.startPeriod);
  const end = periodIndex(scope.endPeriod);
  if (start > end) throw new Error("Planlama ba\u015Flang\u0131\xE7 d\xF6nemi biti\u015F d\xF6neminden sonra olamaz.");
  return Array.from({ length: end - start + 1 }, (_, offset) => periodFromIndex(start + offset));
}
function normalizePlanningScope(scope) {
  periodRange(scope);
  return { startPeriod: scope.startPeriod, endPeriod: scope.endPeriod };
}
function migrateSavedDirectGkmRoute(seed) {
  const master = seed.processMasterData;
  if (seed.productionArea === "cubuk-filtre" || !master) return false;
  const matches = (item) => item.product.trim().toUpperCase() === "R902719812";
  const product = master.products.find(matches);
  if (!product || product.family !== "piston" || product.route || product.processes.length !== 3) return false;
  const [drilling, deburring, gkm] = [...product.processes].sort((a, b) => a.sequence - b.sequence);
  if (drilling.process !== "drilling" || deburring.process !== "deburring" || gkm.process !== "gkm") return false;
  const skipped = (process2) => process2 === "drilling" || process2 === "deburring";
  const hasOpenWork = seed.wipLots?.some((lot) => matches(lot) && lot.availableQuantity > 0 && (skipped(lot.nextProcess ?? nextProcessForWipStage(lot.stage)) || skipped(lot.heldNextProcess ?? (lot.heldFromStage && nextProcessForWipStage(lot.heldFromStage))))) || seed.processCurrentJobs?.some((job) => matches(job) && skipped(job.process));
  if (hasOpenWork) return false;
  product.route = ["turning", "gkm"];
  product.processes = [{ ...gkm, sequence: 1, waitWorkdaysBefore: gkm.waitWorkdaysBefore === 1 ? 0 : gkm.waitWorkdaysBefore }];
  if (seed.orders?.some(matches) || seed.manualBatches?.some(matches) || seed.savedBatches?.some(matches) || seed.machines?.some((machine) => matches(machine.currentJob) && machine.currentJob.quantity > 0) || seed.wipLots?.some((lot) => matches(lot) && lot.availableQuantity > 0)) seed.planNeedsRecalculation = true;
  return true;
}
function migratePlanningSeed(seed, fallbackPeriod = LEGACY_ORDER_PERIOD) {
  if (!isPeriodId(fallbackPeriod)) throw new Error(`Ge\xE7ersiz ge\xE7i\u015F d\xF6nemi: ${fallbackPeriod}`);
  const copy2 = JSON.parse(JSON.stringify(seed));
  promoteFilterMonthlyEvidence(copy2);
  if (copy2.flowSettings !== void 0) copy2.flowSettings = validateFlowSettings(copy2.flowSettings);
  if (copy2.productWeights === void 0) copy2.productWeights = copy2.productionArea === "cubuk-filtre" ? [] : initialProductWeights();
  if (copy2.rawMaterialSettings === void 0) copy2.rawMaterialSettings = initialRawMaterialSettings();
  const previousSchemaVersion = Number(copy2.schemaVersion ?? 0);
  if (previousSchemaVersion < 21 && copy2.manualBatches?.length) copy2.planNeedsRecalculation = true;
  if (previousSchemaVersion < 22 && copy2.flowSettings?.enabled && copy2.processWaitSettings && copy2.manualBatches?.length) copy2.planNeedsRecalculation = true;
  copy2.schemaVersion = CURRENT_PLANNING_SCHEMA_VERSION;
  if (copy2.productionArea === "cubuk-filtre" && !copy2.processMasterData) throw new Error("\xC7ubuk Filtre \xFCretim verileri eksik.");
  if (copy2.productionArea !== "cubuk-filtre" && (previousSchemaVersion < PROCESS_MASTER_DATA_VERSION || !copy2.processMasterData)) {
    copy2.processMasterData = cloneFoundationalProcessMasterData();
  }
  migrateSavedDirectGkmRoute(copy2);
  if (copy2.processMasterData) {
    copy2.processMasterData.products = copy2.processMasterData.products.map((product) => ({
      ...product,
      productGroup: product.productGroup?.trim() || product.family
    }));
    copy2.processMasterData.planningStrategies = {
      ...copy2.processMasterData.planningStrategies,
      drilling: copy2.processMasterData.planningStrategies?.drilling ?? "campaign",
      deburring: copy2.processMasterData.planningStrategies?.deburring ?? "earliest-ready",
      gkm: copy2.processMasterData.planningStrategies?.gkm ?? "earliest-ready"
    };
    copy2.processMasterData.transferBatchQuantities = {
      ...copy2.processMasterData.transferBatchQuantities,
      drilling: copy2.processMasterData.transferBatchQuantities?.drilling ?? 100
    };
    if (previousSchemaVersion < DRILLING_TRANSFER_FLOW_VERSION) {
      copy2.processMasterData.products = copy2.processMasterData.products.map((product) => ({
        ...product,
        processes: product.processes.map((parameter) => parameter.process === "drilling" ? { ...parameter, waitWorkdaysBefore: 0 } : parameter)
      }));
    }
    copy2.processMasterData.resources = copy2.processMasterData.resources.map((resource) => {
      const defaultGroups = resource.process === "gkm" ? resource.id === "V-01" || resource.id === "V-02" || resource.id === "V-03" ? ["piston", "center-pin"] : [] : ["piston", "center-pin"];
      const configureGkm = previousSchemaVersion < PROCESS_RESOURCE_CONFIGURATION_VERSION && resource.process === "gkm";
      return {
        ...resource,
        active: configureGkm ? resource.id === "V-01" || resource.id === "V-02" : resource.active,
        defaultShifts: Math.max(0, Math.min(3, Math.trunc(Number(resource.defaultShifts) || 0))),
        availableStart: Number.isFinite(resource.availableStart) && resource.availableStart > 0 ? Math.floor(resource.availableStart) : void 0,
        planEnd: Number.isFinite(resource.planEnd) && resource.planEnd > 0 ? Math.ceil(resource.planEnd) : void 0,
        eligibleProductGroups: resource.eligibleProductGroups ?? defaultGroups
      };
    });
  }
  copy2.processOperationOverrides = (copy2.processOperationOverrides ?? []).filter(
    (override) => Boolean(override.batchId && override.process && override.resourceId && Number.isFinite(override.requestedStart) && override.requestedStart > 0)
  );
  copy2.products = copy2.products.map((product) => {
    const setupFamily = resolvedProductSetupFamily(product.product, product.setupFamily);
    return setupFamily ? { ...product, setupFamily } : product;
  });
  if (copy2.productionArea !== "cubuk-filtre" && previousSchemaVersion < DOOSAN_ALTERNATIVE_CONFIGURATION_VERSION) {
    const productCodes = ["R902970277", "R902719742", "R902970964"];
    const machineIds = ["C-11", "C-12", "C-08"];
    for (const productCode of productCodes) {
      const product = copy2.products.find((item) => item.product.toUpperCase() === productCode);
      const fallbackShiftRate = machineIds.map((machineId) => Number(copy2.machines.find((machine) => machine.id === machineId)?.rates[productCode]) || 0).find((rate) => rate > 0) ?? (Number(product?.shiftRate) > 0 ? Number(product?.shiftRate) : Number(product?.dailyRate) / 3);
      const preference = copy2.preferences.find((item) => item.key.toUpperCase() === productCode);
      const repairedPreference = {
        key: productCode,
        machines: [...machineIds],
        ruleType: "operational-alternative",
        description: "C-11 ve C-12 i\xE7in C-08 Doosan alternatif tezgah\u0131",
        source: "Operasyon karar\u0131 \xB7 2026-08-27"
      };
      if (preference) Object.assign(preference, repairedPreference);
      else copy2.preferences.push(repairedPreference);
      if (product) {
        product.eligibleMachines = [...machineIds];
        product.alternativeMachines = [...machineIds];
      }
      if (fallbackShiftRate > 0) {
        for (const machineId of machineIds) {
          const machine = copy2.machines.find((item) => item.id === machineId);
          if (machine && !(Number(machine.rates[productCode]) > 0)) machine.rates[productCode] = fallbackShiftRate;
        }
      }
    }
  }
  if (previousSchemaVersion < PRODUCT_FAMILY_SETUP_VERSION) {
    const legacy = copy2.setupSettings;
    copy2.setupSettings = {
      model: "product-family",
      shiftHours: Number.isFinite(legacy?.shiftHours) ? Number(legacy?.shiftHours) : 8,
      sameDiameterHours: 1,
      differentDiameterHours: Number.isFinite(legacy?.differentDiameterHours) ? Number(legacy?.differentDiameterHours) : 3,
      sameFamilyDifferentDiameterHours: 2,
      crossFamilyHours: 5
    };
  }
  copy2.orders = copy2.orders.map((order) => ({
    ...order,
    periodId: isPeriodId(order.periodId) ? order.periodId : fallbackPeriod
  }));
  if (Array.isArray(copy2.demandTargets)) {
    copy2.demandTargets = copy2.demandTargets.map((target) => ({
      ...target,
      periodId: isPeriodId(target.periodId) ? target.periodId : fallbackPeriod
    }));
  }
  copy2.customerOrderOverrides = (copy2.customerOrderOverrides ?? []).map((override) => ({
    product: String(override.product ?? "").trim().toUpperCase(),
    quantity: Math.max(0, Math.trunc(Number(override.quantity) || 0)),
    dueDate: String(override.dueDate ?? "").trim(),
    updatedAt: String(override.updatedAt ?? "")
  })).filter((override) => Boolean(override.product));
  copy2.productionHistory = (copy2.productionHistory ?? []).map((entry) => ({
    ...entry,
    process: entry.process ?? "turning",
    inventoryStatus: entry.inventoryStatus ?? "semi-finished",
    statusChangedAt: entry.statusChangedAt ?? entry.archivedAt
  }));
  copy2.wipLots = (copy2.wipLots ?? []).map((lot) => {
    const completedSteps = lot.completedSteps ?? [];
    const lastStep = completedSteps.at(-1);
    const legacyRouteReadyAt = previousSchemaVersion < FACTORY_ROUTE_CALENDAR_VERSION && lot.stage === "delivery-ready" && lastStep?.process === "gkm" ? addFactoryWorkdays(copy2, lastStep.end, 1) : lot.readyAt;
    return {
      ...lot,
      readyAt: legacyRouteReadyAt,
      availableQuantity: Math.max(0, Number(lot.availableQuantity) || 0),
      deliveredQuantity: Math.max(0, Number(lot.deliveredQuantity) || 0),
      scrappedQuantity: Math.max(0, Number(lot.scrappedQuantity) || 0),
      nextProcess: lot.nextProcess ?? nextProcessForWipStage(lot.stage),
      completedSteps
    };
  });
  copy2.productionInterruptions = copy2.productionInterruptions ?? [];
  copy2.wipMovements = copy2.wipMovements ?? [];
  copy2.chargeJourneyNotes = (copy2.chargeJourneyNotes ?? []).filter((note) => Boolean(note.chargeKey && note.segmentId && note.note?.trim()));
  if (previousSchemaVersion < WIP_LEDGER_VERSION || !copy2.wipLots.length) hydrateWipFromProductionHistory(copy2);
  const activeScopeStart = copy2.activePlanRun?.scope.kind === "customer-weeks" ? inputDateToSerial(copy2.activePlanRun.scope.startDate) : 0;
  copy2.machines = copy2.machines.map((machine) => {
    if (Number.isFinite(machine.operationalAvailableStart)) return machine;
    let operationalAvailableStart = machine.availableStart;
    if (previousSchemaVersion < OPERATIONAL_AVAILABILITY_VERSION && activeScopeStart > 0) {
      const currentJobEnd = Number(machine.currentJob?.end) || 0;
      operationalAvailableStart = currentJobEnd > 0 ? Math.min(machine.availableStart, currentJobEnd) : Math.min(machine.availableStart, activeScopeStart);
    }
    return { ...machine, operationalAvailableStart };
  });
  if (copy2.customerDemand) {
    const previousDemand = copy2.customerDemand;
    copy2.customerDemand = normalizeCustomerDemandDataset(copy2.customerDemand);
    const dateReplacements = new Map([
      [previousDemand.baselineDueDate, copy2.customerDemand.baselineDueDate],
      ...previousDemand.weeks.map((week, index) => [week.weekEnd, copy2.customerDemand.weeks[index]?.weekEnd ?? week.weekEnd])
    ]);
    const overriddenProducts = new Set(copy2.customerOrderOverrides.map((override) => override.product));
    const normalizedCustomerDate = (orderId, value) => dateReplacements.get(value) ?? (orderId.startsWith("confirmed-") ? previousSaturdayIfSunday(value) : value);
    copy2.orders = copy2.orders.map((order) => overriddenProducts.has(order.product.toUpperCase()) ? order : {
      ...order,
      dueDate: normalizedCustomerDate(order.id, order.dueDate),
      partialDeliveryDate: normalizedCustomerDate(order.id, order.partialDeliveryDate),
      deliveryMilestones: order.deliveryMilestones?.map((milestone) => ({
        ...milestone,
        date: normalizedCustomerDate(order.id, milestone.date)
      }))
    });
    if (previousSchemaVersion < CUSTOMER_DEMAND_PLAN_RESET_VERSION) {
      copy2.manualBatches = [];
      copy2.activePlanRun = void 0;
      copy2.planRunSequence = void 0;
      copy2.lastAutomaticPlan = void 0;
    }
  }
  copy2.openingStock = copy2.customerDemand ? {} : Object.entries(copy2.openingStock ?? {}).reduce((stock, [product, quantity2]) => {
    const code2 = product.trim().toUpperCase();
    const normalizedQuantity = Math.max(0, Number(quantity2) || 0);
    if (code2 && normalizedQuantity > 0) stock[code2] = normalizedQuantity;
    return stock;
  }, {});
  const existingScope = copy2.activePlanningScope;
  copy2.activePlanningScope = existingScope && isPeriodId(existingScope.startPeriod) && isPeriodId(existingScope.endPeriod) ? normalizePlanningScope(existingScope) : { startPeriod: fallbackPeriod, endPeriod: fallbackPeriod };
  return copy2;
}

// lib/plan-integrity.ts
var code = (value) => value.trim().toUpperCase();
function fail(message) {
  throw new Error(`Plan g\xFCvenilirlik kontrol\xFC: ${message}`);
}
function unique2(values, label) {
  if (values.some((value) => !value) || new Set(values).size !== values.length) fail(`${label} kimlikleri eksik veya tekrarl\u0131.`);
}
function quantity(value, label) {
  if (!Number.isFinite(value) || value < 0) fail(`${label} sonlu ve s\u0131f\u0131rdan b\xFCy\xFCk veya e\u015Fit olmal\u0131.`);
}
function assertPlanInputs(seed, fixed) {
  shortageExtraChargePolicyForSeed(seed);
  if (seed.processStockSettings) validateProcessStockSettings(seed.processStockSettings, seed.productionArea);
  if (seed.filterSingleMachineThreshold !== void 0 && (seed.productionArea !== "cubuk-filtre" || typeof seed.filterSingleMachineThreshold !== "number" || !Number.isSafeInteger(seed.filterSingleMachineThreshold) || seed.filterSingleMachineThreshold < 0)) fail("Tek tezgah sipari\u015F e\u015Fi\u011Fi ge\xE7ersiz.");
  unique2(seed.orders.map((order) => order.id), "Sipari\u015F");
  unique2(seed.products.map((product) => code(product.product)), "\xDCr\xFCn");
  unique2(seed.machines.map((machine) => machine.id), "Tezgah");
  unique2((seed.productionHistory ?? []).map((entry) => entry.id), "\xDCretim ar\u015Fivi");
  unique2(fixed.map((batch) => batch.id), "Korunan \u015Farj");
  for (const order of seed.orders) {
    quantity(order.quantity, `${order.product} sipari\u015F adedi`);
    if (order.dueDate && !validDate(order.dueDate)) fail(`${order.product} termin tarihi ge\xE7ersiz.`);
    for (const milestone of order.deliveryMilestones ?? []) {
      quantity(milestone.quantity, `${order.product} ara teslim adedi`);
      if (!validDate(milestone.date) || milestone.quantity > order.quantity) fail(`${order.product} ara teslim bilgisi ge\xE7ersiz.`);
    }
  }
  for (const product of seed.products) quantity(product.batchSize, `${product.product} \u015Farj b\xFCy\xFCkl\xFC\u011F\xFC`);
  for (const [product, stock] of Object.entries(seed.openingStock ?? {})) quantity(stock, `${product} a\xE7\u0131l\u0131\u015F sto\u011Fu`);
  for (const entry of seed.productionHistory ?? []) quantity(entry.completedQuantity, `${entry.product} fiili \xFCretim`);
  for (const machine of seed.machines) {
    quantity(machine.currentJob.quantity, `${machine.id} mevcut i\u015F adedi`);
    if (machine.currentJob.quantity > 0 && (!Number.isFinite(machine.currentJob.start) || !Number.isFinite(machine.currentJob.end) || machine.currentJob.end < machine.currentJob.start)) fail(`${machine.id} mevcut i\u015F tarihleri ge\xE7ersiz.`);
    if (machine.active && ![machine.availableStart, machine.planEnd, machine.shiftFactor, machine.capacityFactor ?? 1, machine.finishOffset].every(Number.isFinite)) fail(`${machine.id} tarih veya kapasite girdisi ge\xE7ersiz.`);
    for (const rate of Object.values(machine.rates)) quantity(rate, `${machine.id} \xFCretim h\u0131z\u0131`);
  }
  for (const batch of fixed) {
    quantity(batch.quantity, `${batch.product} korunan \u015Farj adedi`);
    if (batch.status !== "planned" || !seed.machines.some((machine) => machine.id === batch.machineId) || !Number.isFinite(batch.start) || !Number.isFinite(batch.end) || batch.start <= 0 || batch.end < batch.start) fail(`${batch.product} korunan \u015Farj kayd\u0131 ge\xE7ersiz; mevcut plan korundu.`);
  }
}
function validDate(value) {
  const time = Date.parse(`${value}T00:00:00Z`);
  return /^\d{4}-\d{2}-\d{2}$/.test(value) && Number.isFinite(time) && new Date(time).toISOString().slice(0, 10) === value;
}

// lib/plan-run.ts
var PLAN_ENGINE_VERSION = 6;
function clone(value) {
  return JSON.parse(JSON.stringify(value));
}
function inputDateToSerial2(value) {
  if (!value) return 0;
  const timestamp = Date.parse(`${value}T00:00:00Z`);
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value) || !Number.isFinite(timestamp) || new Date(timestamp).toISOString().slice(0, 10) !== value) return Number.NaN;
  return (timestamp - Date.UTC(1899, 11, 30)) / 864e5;
}
function formatDate(value) {
  if (!value) return "\u2014";
  return new Intl.DateTimeFormat("tr-TR", { day: "2-digit", month: "short", year: "numeric", timeZone: "UTC" }).format(/* @__PURE__ */ new Date(`${value}T00:00:00Z`));
}
function metadataForCompletedRanges(optimizationGoal, ranges, policy, planId, version, createdAt, deliveryDeduction) {
  const first = ranges[0];
  const last = ranges.at(-1);
  if (!first || !last) throw new Error("Planlama i\xE7in tamamlanm\u0131\u015F hafta aral\u0131\u011F\u0131 bulunamad\u0131.");
  return {
    planId,
    version,
    engineVersion: PLAN_ENGINE_VERSION,
    optimizationGoal,
    includePriorBacklog: policy.includePriorBacklog,
    allowProductionBeforeScope: policy.allowProductionBeforeScope,
    shortageExtraCharge: { ...policy.shortageExtraCharge },
    deliveryDeduction,
    scope: {
      kind: "customer-weeks",
      startDate: first.startDate,
      endDate: last.endDate,
      label: ranges.map((range, index) => `${index + 1}. ${range.label}`).join(" \xB7 "),
      startWeekId: first.startWeekId,
      endWeekId: last.endWeekId,
      ranges: ranges.map((range) => ({ ...range }))
    },
    createdAt
  };
}
function customerStageSeed(seed, allRanges, completedRangeCount, optimizationGoal, policy, sequenceCreatedAt, updatedAt, options) {
  if (!seed.customerDemand) throw new Error("A\u015Famal\u0131 planlama i\xE7in m\xFC\u015Fteri hafta verisi bulunamad\u0131.");
  if (completedRangeCount < 1 || completedRangeCount > allRanges.length) throw new Error("Planlama aral\u0131\u011F\u0131 s\u0131ras\u0131 ge\xE7ersiz.");
  const completedRanges = allRanges.slice(0, completedRangeCount);
  const first = completedRanges[0];
  const last = completedRanges.at(-1);
  const stageSeed = clone(seed);
  const state = buildWeeklyPlanningState(
    previewFromDataset(seed.customerDemand),
    seed.orders,
    { startWeekId: first.startWeekId, endWeekId: last.endWeekId },
    seed.customerOrderOverrides,
    { includePriorBacklog: policy.includePriorBacklog }
  );
  state.dataset.importedAt = seed.customerDemand.importedAt;
  const orderImport = orderImportMetadataForSeed(stageSeed);
  const deduction = policy.deliveryDeductionFilter && orderImport ? calculateDeliveryDeduction({
    orders: state.orders,
    productionHistory: stageSeed.productionHistory,
    orderImport,
    importProducts: seed.customerDemand.products.map((product) => product.product),
    filter: policy.deliveryDeductionFilter
  }) : null;
  if (deduction) state.orders = deduction.adjustedOrders;
  const filterStandard = seed.productionArea === "cubuk-filtre" && optimizationGoal === "coarse";
  if (filterStandard) {
    state.orders = state.orders.map((order) => ({
      ...order,
      dueDate: last.endDate,
      allowPartial: false,
      partialDeliveryQuantity: 0,
      partialDeliveryDate: "",
      deliveryMilestones: []
    }));
  }
  const metadata = metadataForCompletedRanges(optimizationGoal, completedRanges, policy, sequenceCreatedAt, completedRangeCount, updatedAt, deduction?.snapshot);
  const sequence = allRanges.length > 1 ? {
    planId: sequenceCreatedAt,
    engineVersion: PLAN_ENGINE_VERSION,
    optimizationGoal,
    includePriorBacklog: policy.includePriorBacklog,
    allowProductionBeforeScope: policy.allowProductionBeforeScope,
    shortageExtraCharge: { ...policy.shortageExtraCharge },
    deliveryDeductionFilter: policy.deliveryDeductionFilter,
    ranges: allRanges.map((range) => ({ ...range })),
    completedRangeCount,
    createdAt: sequenceCreatedAt,
    updatedAt
  } : void 0;
  const planEnd = inputDateToSerial2(filterStandard ? last.endDate : state.planEndDate);
  const todayDate = factoryDateInput(updatedAt);
  const planDay = inputDateToSerial2(todayDate);
  if (!options?.allowPastWindow && Number.isFinite(planDay) && planEnd < planDay) {
    throw new Error(`Se\xE7ilen hafta aral\u0131\u011F\u0131n\u0131n plan penceresi bug\xFCnden (${formatDate(todayDate)}) \xF6nce bitiyor. Ge\xE7mi\u015F tarihlere yeni plan atanamaz.`);
  }
  stageSeed.orders = state.orders;
  stageSeed.customerDemand = state.dataset;
  stageSeed.openingStock = {};
  stageSeed.orderCatalog = state.orderCatalog;
  stageSeed.demandTargets = void 0;
  stageSeed.activePlanRun = metadata;
  stageSeed.planNeedsRecalculation = false;
  stageSeed.planRunSequence = sequence;
  const productionStart = inputDateToSerial2(first.startDate);
  for (const machine of stageSeed.machines) {
    const operationalStart = machine.operationalAvailableStart ?? machine.availableStart;
    machine.operationalAvailableStart = operationalStart;
    const requestedStart = filterStandard || !policy.allowProductionBeforeScope ? Math.max(operationalStart, productionStart) : operationalStart;
    machine.availableStart = !options?.allowPastWindow && Number.isFinite(planDay) ? Math.max(requestedStart, planDay) : requestedStart;
    machine.planEnd = planEnd;
  }
  return { seed: stageSeed, metadata, sequence, deliveryPreview: deduction ?? void 0 };
}
function defaultPlanRunShortagePolicy(seed) {
  return seed.productionArea === "cubuk-filtre" ? { enabled: true, thresholdPercent: 0 } : { enabled: false, thresholdPercent: 50 };
}
function planRunDeliveryHistory(seed) {
  const monthly = seed.monthlyCustomerDemand;
  if (!monthly) return seed.productionHistory;
  const coveredMonths = new Set(filterMonthlyMonths(monthly));
  if (isCalendarYearFilterMonthly(monthly)) {
    for (const month of enumerateFilterMonthlyRange(monthly.startDate, monthly.endDate, monthly.year) ?? []) {
      coveredMonths.add(month);
    }
  }
  return seed.productionHistory?.filter((entry) => {
    const instant = effectiveDeliveryTimestamp(entry);
    return instant && coveredMonths.has(factoryDateInput(instant).slice(0, 7));
  });
}
function preparePlanRun(seed, request, createdAt = (/* @__PURE__ */ new Date()).toISOString(), options) {
  if ((seed.schemaVersion ?? 0) < CURRENT_PLANNING_SCHEMA_VERSION && (seed.productionArea !== "cubuk-filtre" || seed.processMasterData)) seed = migratePlanningSeed(seed);
  if (seed.customerDemand) {
    const weeks = seed.customerDemand.weeks;
    const requestedRanges = request.weekRanges?.length ? request.weekRanges : request.monthRange ? [weekScopeForPlanningMonthRange(weeks, request.monthRange)] : [];
    const completedRanges = request.appendToExistingPlan ? completedCustomerPlanRanges(seed) : [];
    const existingGoal = seed.planRunSequence?.optimizationGoal ?? seed.activePlanRun?.optimizationGoal;
    if (request.appendToExistingPlan && existingGoal && request.optimizationGoal !== existingGoal) {
      throw new Error("Plan\u0131n devam\u0131, mevcut planla ayn\u0131 optimizasyon hedefini kullanmal\u0131d\u0131r.");
    }
    const resolvedRanges = resolvePlanningWeekRanges(weeks, [...completedRanges, ...requestedRanges]);
    const allRanges = resolvedRanges.map((range) => ({
      startWeekId: range.startWeekId,
      endWeekId: range.endWeekId,
      startDate: range.startDate,
      endDate: range.endDate,
      label: range.label
    }));
    const completedRangeCount = completedRanges.length;
    const sequenceCreatedAt = request.appendToExistingPlan ? seed.planRunSequence?.planId ?? seed.planRunSequence?.createdAt ?? seed.activePlanRun?.planId ?? seed.activePlanRun?.createdAt ?? createdAt : createdAt;
    const orderImport = orderImportMetadataForSeed(seed);
    const requestedDeliveryFilter = orderImport ? { enabled: request.deliveryDeduction?.enabled ?? true, startAt: request.deliveryDeduction?.startAt ?? orderImport.shipmentsThrough ?? orderImport.importedAt, includeStart: request.deliveryDeduction?.includeStart ?? !orderImport.shipmentsThrough, endAt: createdAt, observedBy: deliveryObservations(seed), dayChoices: request.deliveryDeduction?.dayChoices } : void 0;
    const requestedShortageExtraCharge = normalizeShortageExtraChargePolicy(request.shortageExtraCharge ?? defaultPlanRunShortagePolicy(seed));
    const previousFilter = seed.planRunSequence?.deliveryDeductionFilter ?? seed.activePlanRun?.deliveryDeduction?.filter;
    const policy = request.appendToExistingPlan ? {
      includePriorBacklog: seed.planRunSequence?.includePriorBacklog ?? seed.activePlanRun?.includePriorBacklog ?? true,
      allowProductionBeforeScope: seed.planRunSequence?.allowProductionBeforeScope ?? seed.activePlanRun?.allowProductionBeforeScope ?? true,
      shortageExtraCharge: normalizeShortageExtraChargePolicy(seed.planRunSequence?.shortageExtraCharge ?? seed.activePlanRun?.shortageExtraCharge),
      deliveryDeductionFilter: previousFilter && requestedDeliveryFilter?.dayChoices ? { ...previousFilter, dayChoices: { ...requestedDeliveryFilter.dayChoices, ...previousFilter.dayChoices } } : previousFilter ?? requestedDeliveryFilter
    } : {
      includePriorBacklog: request.includePriorBacklog ?? false,
      allowProductionBeforeScope: request.allowProductionBeforeScope ?? false,
      shortageExtraCharge: requestedShortageExtraCharge,
      deliveryDeductionFilter: requestedDeliveryFilter
    };
    if (seed.productionArea === "cubuk-filtre" && request.optimizationGoal === "coarse") policy.allowProductionBeforeScope = false;
    const preparedStages = allRanges.slice(completedRangeCount).map((_, index) => customerStageSeed(seed, allRanges, completedRangeCount + index + 1, request.optimizationGoal, policy, sequenceCreatedAt, createdAt, options));
    const first = preparedStages[0];
    if (!first) throw new Error("Planlama i\xE7in \xE7al\u0131\u015Ft\u0131r\u0131lacak hafta aral\u0131\u011F\u0131 bulunamad\u0131.");
    return {
      seed: first.seed,
      stages: preparedStages.map((stage) => stage.seed),
      metadata: first.metadata,
      scopeLabel: allRanges[completedRangeCount].label,
      sequence: first.sequence,
      deliveryPreview: first.deliveryPreview
    };
  } else {
    const planningSeed = clone(seed);
    let startDate = request.productionStartDate ?? "";
    const endDate = request.productionEndDate ?? "";
    const previousRun = seed.activePlanRun;
    const monthlyContinuation = Boolean(request.appendToExistingPlan && seed.productionArea === "cubuk-filtre" && seed.monthlyCustomerDemand);
    if (request.appendToExistingPlan && !monthlyContinuation) throw new Error("Devam plan\u0131 i\xE7in ayl\u0131k \xC7ubuk Filtre verisi gerekir.");
    if (monthlyContinuation) {
      if (!previousRun || previousRun.scope.kind !== "production-dates") throw new Error("Devam ettirilecek kay\u0131tl\u0131 tarih plan\u0131 bulunamad\u0131.");
      if (request.optimizationGoal !== previousRun.optimizationGoal) throw new Error("Plan\u0131n devam\u0131, mevcut planla ayn\u0131 optimizasyon hedefini kullanmal\u0131d\u0131r.");
      if (inputDateToSerial2(endDate) <= inputDateToSerial2(previousRun.scope.endDate)) throw new Error("Kademeli plan\u0131n biti\u015Fi mevcut kapsamdan sonra olmal\u0131d\u0131r.");
      if (!inputDateToSerial2(startDate) || inputDateToSerial2(startDate) > inputDateToSerial2(previousRun.scope.endDate) + 1) throw new Error("Yeni kapsam mevcut plan\u0131n hemen arkas\u0131ndan ba\u015Flamal\u0131d\u0131r.");
      startDate = previousRun.scope.startDate;
    }
    const start = inputDateToSerial2(startDate);
    const end = inputDateToSerial2(endDate);
    if (!start || !end || start > end) throw new Error("Planlama ba\u015Flang\u0131\xE7 ve biti\u015F tarihini kontrol edin.");
    const todayDate = factoryDateInput(createdAt);
    const planDay = inputDateToSerial2(todayDate);
    if (!options?.allowPastWindow && Number.isFinite(planDay) && end < planDay) {
      throw new Error(`Plan biti\u015F tarihi bug\xFCnden (${formatDate(todayDate)}) \xF6nce olamaz. Ge\xE7mi\u015F tarihlere yeni plan atanamaz.`);
    }
    for (const machine of planningSeed.machines) {
      const operationalStart = machine.operationalAvailableStart ?? machine.availableStart;
      machine.operationalAvailableStart = operationalStart;
      const effectiveFloor = !options?.allowPastWindow && Number.isFinite(planDay) ? planDay : Number.NEGATIVE_INFINITY;
      machine.availableStart = Math.max(operationalStart, start, effectiveFloor);
      machine.planEnd = end;
    }
    if (planningSeed.monthlyCustomerDemand) {
      const source = planningSeed.monthlyCustomerDemand.openingStock;
      if (source && !(planningSeed.filterInitialStockSetup ?? planningSeed.monthlyCustomerDemand.stockReconciliation)) throw new Error("Ba\u015Flang\u0131\xE7 stoklar\u0131n\u0131 Sipari\u015Fler ekran\u0131nda uzla\u015Ft\u0131r\u0131n. Kaynak say\u0131m\u0131 hen\xFCz plana uygulanmad\u0131.");
      const data = { ...planningSeed.monthlyCustomerDemand, startDate, endDate };
      const monthly = buildFilterMonthlyOrders(planningSeed, data);
      planningSeed.monthlyCustomerDemand = data;
      planningSeed.orders = monthly.orders;
      planningSeed.orderImportGrossOrders = clone(monthly.orders);
    }
    const orderImport = orderImportMetadataForSeed(planningSeed);
    const deliveryFilter = orderImport ? { enabled: planningSeed.monthlyCustomerDemand ? true : request.deliveryDeduction?.enabled ?? true, startAt: planningSeed.monthlyCustomerDemand ? orderImport.shipmentsThrough ?? orderImport.importedAt : request.deliveryDeduction?.startAt ?? orderImport.shipmentsThrough ?? orderImport.importedAt, includeStart: planningSeed.monthlyCustomerDemand ? false : request.deliveryDeduction?.includeStart ?? !orderImport.shipmentsThrough, endAt: createdAt, observedBy: deliveryObservations(planningSeed), dayChoices: request.deliveryDeduction?.dayChoices } : void 0;
    const deduction = orderImport && deliveryFilter ? calculateDeliveryDeduction({
      orders: planningSeed.orderImportGrossOrders ?? planningSeed.orders,
      productionHistory: planRunDeliveryHistory(planningSeed),
      orderImport,
      importProducts: planningSeed.orderCatalog ?? planningSeed.orders.map((order) => order.product),
      filter: deliveryFilter
    }) : null;
    if (deduction) planningSeed.orders = deduction.adjustedOrders;
    const metadata = {
      ...seed.productionArea === "cubuk-filtre" ? { chargeIdNamespace: chargeIdNamespace() } : {},
      planId: monthlyContinuation ? previousRun.planId ?? previousRun.createdAt : createdAt,
      version: monthlyContinuation ? (previousRun.version ?? 1) + 1 : 1,
      engineVersion: PLAN_ENGINE_VERSION,
      optimizationGoal: request.optimizationGoal,
      shortageExtraCharge: normalizeShortageExtraChargePolicy(request.shortageExtraCharge ?? defaultPlanRunShortagePolicy(seed)),
      deliveryDeduction: deduction?.snapshot,
      scope: {
        kind: "production-dates",
        startDate,
        endDate,
        label: `${formatDate(startDate)}\u2013${formatDate(endDate)}`
      },
      createdAt
    };
    planningSeed.activePlanRun = metadata;
    planningSeed.planNeedsRecalculation = false;
    planningSeed.planRunSequence = void 0;
    return { seed: planningSeed, stages: [planningSeed], metadata, scopeLabel: metadata.scope.label, deliveryPreview: deduction ?? void 0 };
  }
}
function completedCustomerPlanRanges(seed) {
  if (!seed.customerDemand || seed.activePlanRun?.scope.kind !== "customer-weeks") {
    throw new Error("Devam\u0131na aral\u0131k eklenecek tamamlanm\u0131\u015F bir m\xFC\u015Fteri plan\u0131 bulunamad\u0131.");
  }
  const sequence = seed.planRunSequence;
  if (sequence && sequence.completedRangeCount < sequence.ranges.length) {
    throw new Error("\xD6nce bekleyen s\u0131radaki planlama aral\u0131\u011F\u0131n\u0131 tamamlay\u0131n.");
  }
  const metadataRanges = seed.activePlanRun.scope.ranges;
  const ranges = metadataRanges?.length ? metadataRanges.map((range) => ({ startWeekId: range.startWeekId, endWeekId: range.endWeekId })) : [{
    startWeekId: seed.activePlanRun.scope.startWeekId ?? seed.customerDemand.activeScope.startWeekId,
    endWeekId: seed.activePlanRun.scope.endWeekId ?? seed.customerDemand.activeScope.endWeekId
  }];
  if (!ranges[0]?.startWeekId || !ranges.at(-1)?.endWeekId) {
    throw new Error("Mevcut plan\u0131n ISO hafta kapsam\u0131 bulunamad\u0131.");
  }
  return ranges;
}

// lib/scenario-safety.ts
function copy(value) {
  return JSON.parse(JSON.stringify(value));
}
function planningCalculationView(seed) {
  if (!seed.activePlanRun) return seed;
  try {
    return projectPlanningRunInputs(seed, seed.activePlanRun);
  } catch {
    return { ...seed, planNeedsRecalculation: true };
  }
}
function projectPlanningRunInputs(world, run) {
  if (!run) return world;
  const request = {
    optimizationGoal: run.optimizationGoal,
    includePriorBacklog: run.includePriorBacklog,
    allowProductionBeforeScope: run.allowProductionBeforeScope,
    shortageExtraCharge: run.shortageExtraCharge,
    deliveryDeduction: run.deliveryDeduction?.filter
  };
  if (run.scope.kind === "production-dates") {
    request.productionStartDate = run.scope.startDate;
    request.productionEndDate = run.scope.endDate;
  } else {
    request.weekRanges = [{
      startWeekId: run.scope.startWeekId ?? run.scope.ranges?.[0]?.startWeekId ?? "",
      endWeekId: run.scope.endWeekId ?? run.scope.ranges?.at(-1)?.endWeekId ?? ""
    }];
  }
  const preparedSource = copy(world);
  promoteFilterMonthlyEvidence(preparedSource);
  const prepared = preparePlanRun(preparedSource, request, run.createdAt, { allowPastWindow: true }).seed;
  const projected = copy(preparedSource);
  for (const field of ["orders", "customerDemand", "openingStock", "orderImport", "orderImportGrossOrders", "monthlyCustomerDemand", "orderCatalog"]) {
    if (Object.hasOwn(prepared, field)) projected[field] = structuredClone(prepared[field]);
    else delete projected[field];
  }
  projected.machines = projected.machines.map((machine) => {
    const planned = prepared.machines.find((row) => row.id === machine.id);
    return { ...machine, availableStart: planned.availableStart, planEnd: planned.planEnd };
  });
  return projected;
}

// lib/delivery-plan.ts
var DAY_MS2 = 864e5;
var MAX_DELIVERY_PLAN_WEEKS = 53;
var MAX_DELIVERY_PLAN_DAY_COLUMNS = 160;
var DeliveryDayLimitError = class extends Error {
};
var DAY_NAMES = ["Paz", "Pzt", "Sal", "\xC7ar", "Per", "Cum", "Cmt"];
function serialToIsoDate(serial2) {
  return excelSerialToDate(Math.floor(serial2)).toISOString().slice(0, 10);
}
function isoDateToSerial(value) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return Number.NaN;
  const timestamp = Date.parse(`${value}T00:00:00Z`);
  if (!Number.isFinite(timestamp) || new Date(timestamp).toISOString().slice(0, 10) !== value) return Number.NaN;
  return (timestamp - Date.UTC(1899, 11, 30)) / DAY_MS2;
}
function isoWeek(serial2) {
  const date = excelSerialToDate(Math.floor(serial2));
  const day = date.getUTCDay() || 7;
  date.setUTCDate(date.getUTCDate() + 4 - day);
  const yearStart = new Date(Date.UTC(date.getUTCFullYear(), 0, 1));
  return Math.ceil(((date.getTime() - yearStart.getTime()) / DAY_MS2 + 1) / 7);
}
function weekStart(serial2) {
  const date = excelSerialToDate(Math.floor(serial2));
  const day = date.getUTCDay() || 7;
  return Math.floor(serial2) - day + 1;
}
function deliveryPlanDefaultRange(today = factoryDateInput()) {
  const todaySerial = isoDateToSerial(today);
  const start = weekStart(todaySerial);
  return { startDate: serialToIsoDate(start), endDate: serialToIsoDate(start + 41) };
}
function scheduledCompletionEvents(seed, result, snapshot) {
  return buildDeliveryReadinessEvents(seed, result, void 0, snapshot);
}
function deliveryPlanRangeWeekCount(range) {
  const start = isoDateToSerial(range.startDate);
  const end = isoDateToSerial(range.endDate);
  if (!Number.isFinite(start) || !Number.isFinite(end)) throw new Error("Ba\u015Flang\u0131\xE7 ve biti\u015F tarihini se\xE7in.");
  if (end < start) throw new Error("Biti\u015F tarihi ba\u015Flang\u0131\xE7 tarihinden \xF6nce olamaz.");
  const weekCount = Math.floor((weekStart(end) - weekStart(start)) / 7) + 1;
  if (weekCount > MAX_DELIVERY_PLAN_WEEKS) throw new Error(`Teslimat plan\u0131 en fazla ${MAX_DELIVERY_PLAN_WEEKS} takvim haftas\u0131n\u0131 kapsayabilir.`);
  return weekCount;
}
function deliveryActuals(seed, start, end, snapshot) {
  const dailyDemand = seed.dailyCustomerDemand ?? seed.monthlyCustomerDemand;
  const cutoff = isoDateToSerial(seed.customerDemand?.snapshotDate ?? "");
  const seenDeliveries = /* @__PURE__ */ new Set();
  const saved = (seed.productionHistory ?? []).flatMap((entry) => {
    if (entry.inventoryStatus !== "delivered" || entry.completedQuantity <= 0) return [];
    if (seenDeliveries.has(entry.id)) return [];
    seenDeliveries.add(entry.id);
    const timestamp = effectiveDeliveryTimestamp(entry);
    const deliveredAt = timestamp ? isoDateToSerial(factoryDateInput(timestamp)) : Number.NaN;
    if (!Number.isFinite(deliveredAt) || deliveredAt < start || deliveredAt >= end + 1) return [];
    return [{ id: entry.id, product: entry.product.trim().toUpperCase(), quantity: Math.max(0, Math.trunc(entry.completedQuantity)), deliveredAt, beforeSnapshot: dailyDemand ? deliveryAtOrBeforeCutoff(timestamp, seed.orderImport?.shipmentsThrough ?? "") : deliveredAt < cutoff }];
  });
  const unposted = unpostedShipmentLines(seed, snapshot).flatMap((item) => {
    if (item.quantity <= 0 || seenDeliveries.has(item.id)) return [];
    seenDeliveries.add(item.id);
    const dayOnly = /^\d{4}-\d{2}-\d{2}$/.test(item.documentAt);
    const timestamp = dayOnly ? item.documentAt : Number.isFinite(Date.parse(item.documentAt)) ? new Date(item.documentAt).toISOString() : "";
    const deliveredAt = dayOnly ? isoDateToSerial(item.documentAt) : timestamp ? isoDateToSerial(factoryDateInput(timestamp)) : Number.NaN;
    if (!Number.isFinite(deliveredAt) || deliveredAt < start || deliveredAt >= end + 1) return [];
    return [{
      id: item.id,
      product: item.product,
      quantity: Math.max(0, Math.trunc(item.quantity)),
      deliveredAt,
      beforeSnapshot: dailyDemand ? deliveryAtOrBeforeCutoff(timestamp, seed.orderImport?.shipmentsThrough ?? "") : deliveredAt < cutoff
    }];
  });
  return [...saved, ...unposted];
}
function customerWeekQuantity(item, weekId) {
  const point = item.weeklyDemands.find((week) => week.weekId === weekId);
  return point && Number.isFinite(point.balance) ? Math.max(0, Math.trunc(-point.balance)) : null;
}
function buildDeliveryPlanPayload(seed, result, range = deliveryPlanDefaultRange(), today = factoryDateInput(), readiness, granularity, snapshot) {
  const start = isoDateToSerial(range.startDate);
  const end = isoDateToSerial(range.endDate);
  const weekCount = deliveryPlanRangeWeekCount(range);
  const firstWeek = weekStart(start);
  const currentWeekStart = weekStart(isoDateToSerial(today));
  const customerDemand = seed.customerDemand;
  const dailyDemand = seed.dailyCustomerDemand ?? seed.monthlyCustomerDemand;
  const orderDate = customerDemand?.snapshotDate ?? dailyDemand?.snapshotDate ?? "";
  const cutoff = customerDemand || dailyDemand ? isoDateToSerial(orderDate) : Number.NaN;
  if (customerDemand && !Number.isFinite(cutoff)) throw new Error("M\xFC\u015Fteri dosyas\u0131n\u0131n sipari\u015F tarihi ge\xE7erli de\u011Fil. Dosyay\u0131 yeniden y\xFCkleyin.");
  const calendarWeeks = Array.from({ length: weekCount }, (_, index) => ({ start: firstWeek + index * 7, label: `KW${isoWeek(firstWeek + index * 7)}` }));
  const carryoverLots = activeWipLots(seed);
  const { byLot } = shipmentStock(seed, snapshot);
  const carryoverByProduct = /* @__PURE__ */ new Map();
  for (const lot of carryoverLots) {
    if (readiness?.excludedLotIds?.has(lot.id)) continue;
    const product = lot.product.trim().toUpperCase();
    carryoverByProduct.set(product, (carryoverByProduct.get(product) ?? 0) + filterSupplyGoodPieces(seed, lot.product, Math.max(0, Math.trunc(lot.availableQuantity) - (byLot.get(lot.id) ?? 0)), lot.stage === "delivery-ready"));
  }
  const completions = (readiness?.events ?? scheduledCompletionEvents(seed, result, snapshot)).filter((completion) => completion.readyAt >= start && completion.readyAt < end + 1);
  const delivered = deliveryActuals(seed, start, end, snapshot);
  const weekColumns = () => calendarWeeks.flatMap((calendarWeek) => {
    const week = { ...calendarWeek, span: 7 };
    const columns = [];
    const hasActual = delivered.some((entry) => weekStart(entry.deliveredAt) === week.start);
    if (customerDemand) {
      if (week.start <= weekStart(cutoff)) columns.push({ ...week, label: `${week.label}
Sipari\u015F \xF6ncesi
Ger\xE7ekle\u015Fen`, kind: "actual-before-order" });
      if (week.start >= weekStart(cutoff) && (week.start <= currentWeekStart || hasActual)) columns.push({ ...week, label: `${week.label}
Sipari\u015F sonras\u0131
Ger\xE7ekle\u015Fen`, kind: "actual-after-order" });
    } else if (seed.monthlyCustomerDemand) {
      const shipments = delivered.filter((entry) => weekStart(entry.deliveredAt) === week.start);
      if (shipments.some((entry) => entry.beforeSnapshot)) columns.push({ ...week, label: `${week.label}
Sipari\u015F \xF6ncesi
Ger\xE7ekle\u015Fen`, kind: "actual-before-order" });
      if (shipments.some((entry) => !entry.beforeSnapshot)) columns.push({ ...week, label: `${week.label}
Sipari\u015F sonras\u0131
Ger\xE7ekle\u015Fen`, kind: "actual-after-order" });
    } else if (week.start <= currentWeekStart || hasActual) {
      columns.push({ ...week, label: `${week.label}
Ger\xE7ekle\u015Fen`, kind: "actual" });
    }
    if (week.start === currentWeekStart) columns.push({ ...week, label: `${week.label}'e
Devreden`, kind: "carryover" });
    if (week.start >= currentWeekStart || completions.some((entry) => weekStart(entry.readyAt) === week.start)) columns.push({ ...week, label: `${week.label}
Plan`, kind: "plan" });
    return columns;
  });
  const dayColumns = (includeEmptyPastWorkdays) => {
    const todaySerial = isoDateToSerial(today);
    const hasSnapshotSplit = Boolean(customerDemand || dailyDemand);
    const columns = [];
    for (let day = start; day <= end; day += 1) {
      const date = excelSerialToDate(day);
      const label = `${String(date.getUTCDate()).padStart(2, "0")}.${String(date.getUTCMonth() + 1).padStart(2, "0")} ${DAY_NAMES[date.getUTCDay()]}`;
      const actual = delivered.filter((entry) => entry.deliveredAt === day);
      if (hasSnapshotSplit) {
        const hasBefore = actual.some((entry) => entry.beforeSnapshot);
        const hasAfter = actual.some((entry) => !entry.beforeSnapshot);
        if (hasBefore) columns.push({ start: day, span: 1, label: `${label}
Sipari\u015F \xF6ncesi
Ger\xE7ekle\u015Fen`, kind: "actual-before-order" });
        if (hasAfter) columns.push({ start: day, span: 1, label: `${label}
Sipari\u015F sonras\u0131
Ger\xE7ekle\u015Fen`, kind: "actual-after-order" });
        if (includeEmptyPastWorkdays && !hasBefore && !hasAfter && day <= todaySerial && date.getUTCDay() !== 0) {
          const beforeCutoff = Number.isFinite(cutoff) && day < cutoff;
          columns.push({
            start: day,
            span: 1,
            label: beforeCutoff ? `${label}
Sipari\u015F \xF6ncesi
Ger\xE7ekle\u015Fen` : `${label}
Sipari\u015F sonras\u0131
Ger\xE7ekle\u015Fen`,
            kind: beforeCutoff ? "actual-before-order" : "actual-after-order"
          });
        }
      } else if (actual.length > 0 || includeEmptyPastWorkdays && day <= todaySerial && date.getUTCDay() !== 0) {
        columns.push({ start: day, span: 1, label: `${label}
Ger\xE7ekle\u015Fen`, kind: "actual" });
      }
      if (day === todaySerial) columns.push({ start: day, span: 1, label: `${label}
Devreden`, kind: "carryover" });
      const planned = completions.some((entry) => Math.floor(entry.readyAt) === day);
      if (planned || day >= todaySerial && date.getUTCDay() !== 0) columns.push({ start: day, span: 1, label: `${label}
Plan`, kind: "plan" });
    }
    if (!columns.length) columns.push({ start: end, span: 1, label: `${serialToIsoDate(end).slice(8)}.${serialToIsoDate(end).slice(5, 7)}
Plan`, kind: "plan" });
    if (columns.length > MAX_DELIVERY_PLAN_DAY_COLUMNS) throw new DeliveryDayLimitError(`G\xFCnl\xFCk teslimat plan\u0131 en fazla ${MAX_DELIVERY_PLAN_DAY_COLUMNS} s\xFCtun i\xE7erebilir. Tarih aral\u0131\u011F\u0131n\u0131 k\u0131salt\u0131n.`);
    return columns;
  };
  const useDaily = granularity ? granularity === "daily" : Boolean(dailyDemand);
  const weeks = useDaily ? dayColumns(granularity === "daily" && !dailyDemand) : weekColumns();
  const orderHorizonEnd = weekStart(end) + 6;
  const orderQuantityByProduct = /* @__PURE__ */ new Map();
  const familyByProduct2 = /* @__PURE__ */ new Map();
  if (customerDemand) {
    const selectedWeek = customerDemand.weeks.find((week) => isoDateToSerial(week.weekStart) === weekStart(end));
    if (!selectedWeek) throw new Error("Se\xE7ilen biti\u015F haftas\u0131 m\xFC\u015Fteri dosyas\u0131nda yok. Dosyadaki haftalardan birini se\xE7in veya g\xFCncel dosyay\u0131 y\xFCkleyin.");
    for (const item of customerDemand.products) {
      const product = item.product.trim().toUpperCase();
      const quantity2 = customerWeekQuantity(item, selectedWeek.id);
      if (quantity2 === null) throw new Error(`${product} i\xE7in se\xE7ilen haftan\u0131n m\xFC\u015Fteri ihtiyac\u0131 bulunamad\u0131.`);
      if (quantity2 > 0) orderQuantityByProduct.set(product, quantity2);
      familyByProduct2.set(product, item.family.trim().toUpperCase());
    }
  } else if (dailyDemand) {
    for (const order of seed.orderImportGrossOrders ?? seed.orders) {
      const milestones = (order.deliveryMilestones ?? []).filter((item) => item.date <= range.endDate);
      const quantity2 = !order.dueDate || order.dueDate <= range.endDate ? order.quantity : Math.min(order.quantity, Math.max(0, ...milestones.map((item) => item.quantity)));
      if (quantity2 > 0) orderQuantityByProduct.set(order.product, (orderQuantityByProduct.get(order.product) ?? 0) + quantity2);
    }
  } else for (const order of (seed.orderImportGrossOrders?.length ? seed.orderImportGrossOrders : seed.orders).filter((item) => {
    if (item.quantity <= 0) return false;
    const dueAt = isoDateToSerial(item.dueDate);
    return !Number.isFinite(dueAt) || dueAt < orderHorizonEnd + 1;
  })) {
    const product = order.product.trim().toUpperCase();
    orderQuantityByProduct.set(product, (orderQuantityByProduct.get(product) ?? 0) + Math.max(0, Math.trunc(order.quantity)));
  }
  const products = [.../* @__PURE__ */ new Set([
    ...orderQuantityByProduct.keys(),
    ...delivered.map((entry) => entry.product),
    ...carryoverByProduct.keys(),
    ...completions.map((completion) => completion.product),
    ...readiness?.products ?? []
  ])];
  return {
    startDate: range.startDate,
    endDate: range.endDate,
    category: seed.monthlyCustomerDemand ? "\xC7ubuk Filtre \xB7 Sa\u011Flam adet" : "\xDCretim",
    orderDate,
    sourceFile: customerDemand?.sourceFile ?? seed.orderImport?.sourceFile ?? "",
    demandSource: customerDemand ? "customer-snapshot" : seed.orderImport ? "imported-orders" : "manual-orders",
    weeks: weeks.map(({ label, kind }) => ({ label, kind })),
    rows: products.map((product) => ({
      product,
      family: familyByProduct2.get(product) || (() => {
        const family = resolvedProductSetupFamily(product, seed.products?.find((item) => item.product === product)?.setupFamily);
        return family === "piston" ? "PISTON" : family === "center-pin" ? "CENTER PIN" : family === "cubuk-filtre" ? "\xC7UBUK F\u0130LTRE" : "";
      })(),
      orderQuantity: orderQuantityByProduct.get(product) ?? 0,
      weeklyQuantities: weeks.map((week) => {
        if (week.kind === "carryover") return carryoverByProduct.get(product) ?? 0;
        if (week.kind === "actual" || week.kind === "actual-before-order" || week.kind === "actual-after-order") return delivered.filter((entry) => week.kind === "actual" || (week.kind === "actual-before-order" ? entry.beforeSnapshot : !entry.beforeSnapshot)).filter((entry) => entry.product === product && entry.deliveredAt >= Math.max(start, week.start) && entry.deliveredAt < Math.min(end + 1, week.start + week.span)).reduce((sum, entry) => sum + entry.quantity, 0);
        return completions.filter((completion) => completion.product === product && completion.readyAt >= Math.max(start, week.start) && completion.readyAt < Math.min(end + 1, week.start + week.span)).reduce((sum, completion) => sum + Math.max(0, Math.trunc(completion.quantity)), 0);
      })
    }))
  };
}

// lib/delivery-tracking.ts
function buildDeliveryTrackingModel(seed, events, today, cpmSnapshot) {
  const snapshot = seed.customerDemand;
  if (!snapshot) return null;
  const baselineLabel = snapshot.baselineLabel || "< CW";
  const weeks = snapshot.weeks ?? [];
  if (!weeks.length) {
    return {
      baselineLabel,
      snapshotDate: snapshot.snapshotDate,
      sourceFile: snapshot.sourceFile,
      columns: [],
      rows: [],
      hasMissingBalance: [],
      actualShortageTotals: [],
      sourceNeeds: [],
      actualOpenDemands: [],
      actualNegativeCounts: [],
      projectedShortageTotals: [],
      projectedOpenDemands: [],
      projectedNegativeCounts: [],
      consignmentTotals: [],
      consignmentCounts: []
    };
  }
  const columns = [
    {
      id: "__baseline__",
      label: baselineLabel || `< ${weeks[0].label}`,
      shortLabel: baselineLabel || `< W${String(weeks[0].isoWeek).padStart(2, "0")}`,
      kind: "baseline",
      endExclusive: isoDateToSerial(weeks[0].weekStart)
    },
    ...weeks.map((week) => ({
      id: week.id,
      label: week.label,
      shortLabel: `W${String(week.isoWeek ?? isoWeek(isoDateToSerial(week.weekStart))).padStart(2, "0")}`,
      kind: "week",
      weekStart: week.weekStart,
      endExclusive: isoDateToSerial(week.weekStart) + 7
    }))
  ];
  const colCount = columns.length;
  const lastEndExclusive = columns[colCount - 1].endExclusive;
  const cutoff = isoDateToSerial(snapshot.snapshotDate);
  const current = weekStart(isoDateToSerial(today));
  const actualByProduct = /* @__PURE__ */ new Map();
  const plannedByProduct = /* @__PURE__ */ new Map();
  function addCumulative(target, day, product, quantity2) {
    if (!Number.isFinite(day) || !Number.isFinite(quantity2) || quantity2 <= 0 || day >= lastEndExclusive) return;
    const colIdx = columns.findIndex((col) => day < col.endExclusive);
    if (colIdx < 0) return;
    const code2 = product.trim().toUpperCase();
    const buckets = target.get(code2) ?? new Array(colCount).fill(0);
    for (let i = colIdx; i < colCount; i += 1) {
      buckets[i] += quantity2;
    }
    target.set(code2, buckets);
  }
  if (Number.isFinite(cutoff)) {
    for (const entry of deliveryActuals(seed, cutoff, lastEndExclusive - 1, cpmSnapshot)) {
      if (!entry.beforeSnapshot && entry.deliveredAt >= cutoff && entry.deliveredAt < current + 7) {
        addCumulative(actualByProduct, entry.deliveredAt, entry.product, entry.quantity);
      }
    }
  }
  for (const event of events) {
    const day = Math.floor(event.readyAt);
    if (event.readyAt >= current && day < lastEndExclusive) {
      addCumulative(plannedByProduct, day, event.product, Math.max(0, Math.trunc(event.quantity)));
    }
  }
  const rows = snapshot.products.map((item) => {
    const product = item.product.trim().toUpperCase();
    const family = (item.family ?? "").trim().toUpperCase();
    const rawBaseline = Number.isFinite(item.baselineBalance) ? Math.trunc(item.baselineBalance) : 0;
    const byWeekId = new Map((item.weeklyDemands ?? []).map((point) => [point.weekId, point]));
    const actualBuckets = actualByProduct.get(product) ?? new Array(colCount).fill(0);
    const plannedBuckets = plannedByProduct.get(product) ?? new Array(colCount).fill(0);
    const sourceBalances = [];
    const actualBalances = [];
    const projectedBalances = [];
    const consignments = [];
    for (let idx = 0; idx < colCount; idx += 1) {
      const col = columns[idx];
      let source;
      if (col.kind === "baseline") {
        source = rawBaseline;
      } else {
        const point = byWeekId.get(col.id);
        source = point && Number.isFinite(point.balance) ? Math.trunc(point.balance) : null;
      }
      sourceBalances.push(source);
      if (source === null) {
        actualBalances.push(null);
        projectedBalances.push(null);
        consignments.push(null);
      } else {
        const actual = source + actualBuckets[idx];
        const projected = actual + plannedBuckets[idx];
        actualBalances.push(actual);
        projectedBalances.push(projected);
        consignments.push(Math.max(0, actual));
      }
    }
    return {
      product,
      family,
      availableQuantity: Math.max(0, Math.trunc(item.availableQuantity || 0)),
      sourceBalances,
      actualAdded: actualBuckets,
      plannedAdded: plannedBuckets,
      actualBalances,
      projectedBalances,
      consignments
    };
  });
  const hasMissingBalance = columns.map(
    (col, idx) => col.kind === "week" && rows.some((row) => row.sourceBalances[idx] === null)
  );
  const sourceNeeds = columns.map((_, idx) => hasMissingBalance[idx] ? null : rows.reduce((sum, row) => sum + Math.max(0, -(row.sourceBalances[idx] ?? 0)), 0));
  const actualShortageTotals = columns.map(
    (_, idx) => rows.reduce((sum, row) => {
      const val = row.actualBalances[idx];
      return val !== null && val < 0 ? sum + val : sum;
    }, 0)
  );
  const actualOpenDemands = columns.map(
    (_, idx) => hasMissingBalance[idx] ? null : Math.abs(actualShortageTotals[idx])
  );
  const actualNegativeCounts = columns.map(
    (_, idx) => rows.reduce((sum, row) => {
      const val = row.actualBalances[idx];
      return val !== null && val < 0 ? sum + 1 : sum;
    }, 0)
  );
  const projectedShortageTotals = columns.map(
    (_, idx) => rows.reduce((sum, row) => {
      const val = row.projectedBalances[idx];
      return val !== null && val < 0 ? sum + val : sum;
    }, 0)
  );
  const projectedOpenDemands = columns.map(
    (_, idx) => hasMissingBalance[idx] ? null : Math.abs(projectedShortageTotals[idx])
  );
  const projectedNegativeCounts = columns.map(
    (_, idx) => rows.reduce((sum, row) => {
      const val = row.projectedBalances[idx];
      return val !== null && val < 0 ? sum + 1 : sum;
    }, 0)
  );
  const consignmentTotals = columns.map(
    (_, idx) => rows.reduce((sum, row) => {
      const val = row.consignments[idx];
      return val !== null && val > 0 ? sum + val : sum;
    }, 0)
  );
  const consignmentCounts = columns.map(
    (_, idx) => rows.reduce((sum, row) => {
      const val = row.consignments[idx];
      return val !== null && val > 0 ? sum + 1 : sum;
    }, 0)
  );
  return {
    baselineLabel,
    snapshotDate: snapshot.snapshotDate,
    sourceFile: snapshot.sourceFile,
    columns,
    rows,
    hasMissingBalance,
    sourceNeeds,
    actualShortageTotals,
    actualOpenDemands,
    actualNegativeCounts,
    projectedShortageTotals,
    projectedOpenDemands,
    projectedNegativeCounts,
    consignmentTotals,
    consignmentCounts
  };
}

// lib/delivery-weeks.ts
function deliveryChartWeeks(seed, range, events, today, cpmSnapshot) {
  const start = isoDateToSerial(range.startDate), end = isoDateToSerial(range.endDate);
  const first = weekStart(start), current = weekStart(isoDateToSerial(today));
  const snapshot = seed.customerDemand;
  const cutoff = snapshot ? isoDateToSerial(snapshot.snapshotDate) : start;
  const baselinesByMonday = new Map((seed.weeklyDeliveryBaselines ?? []).map((item) => [item.monday, item]));
  const historyByMonday = new Map((seed.weeklyDeliveryHistory ?? []).map((item) => [item.monday, item]));
  const weeks = Array.from({ length: deliveryPlanRangeWeekCount(range) }, (_, index) => {
    const mondaySerial = first + index * 7;
    const monday = excelSerialToDate(mondaySerial).toISOString().slice(0, 10);
    return {
      label: "W" + String(isoWeek(mondaySerial)).padStart(2, "0"),
      monday,
      period: mondaySerial < current ? "past" : mondaySerial === current ? "current" : "future",
      actual: 0,
      planned: 0,
      initialPlanned: baselinesByMonday.get(monday)?.totalPlanned ?? null,
      actualOpenDemand: null,
      projectedOpenDemand: null,
      demand: null,
      consignment: null
    };
  });
  for (const entry of deliveryActuals(seed, Math.min(start, cutoff), end, cpmSnapshot)) {
    if (entry.deliveredAt >= start) {
      const idx = Math.floor((entry.deliveredAt - first) / 7);
      if (idx >= 0 && idx < weeks.length) weeks[idx].actual += entry.quantity;
    }
  }
  for (const { readyAt, quantity: quantity2 } of events) {
    if (!(readyAt >= current && readyAt < end + 1)) continue;
    const pieces = Math.max(0, Math.trunc(quantity2));
    if (readyAt >= start) {
      const idx = Math.floor((readyAt - first) / 7);
      if (idx >= 0 && idx < weeks.length) weeks[idx].planned += pieces;
    }
  }
  const model = buildDeliveryTrackingModel(seed, events, today, cpmSnapshot);
  const colIndexByMonday = /* @__PURE__ */ new Map();
  if (model) {
    model.columns.forEach((col, idx) => {
      if (col.kind === "week" && col.weekStart) colIndexByMonday.set(col.weekStart, idx);
    });
  }
  for (const week of weeks) {
    const colIdx = colIndexByMonday.get(week.monday);
    if (model && colIdx !== void 0) {
      const actualOpen = model.actualOpenDemands[colIdx];
      const projectedOpen = model.projectedOpenDemands[colIdx];
      const consignment = model.hasMissingBalance[colIdx] ? null : model.consignmentTotals[colIdx];
      week.sourceNeed = model.sourceNeeds[colIdx];
      week.actualOpenDemand = actualOpen;
      week.demand = actualOpen;
      week.projectedOpenDemand = week.period === "past" ? null : projectedOpen;
      week.consignment = consignment;
      continue;
    }
    const frozen = historyByMonday.get(week.monday);
    if (frozen && week.period === "past") {
      week.sourceNeed = frozen.sourceNeed ?? null;
      week.actualOpenDemand = frozen.actualOpenDemand;
      week.demand = frozen.actualOpenDemand;
      week.projectedOpenDemand = null;
      week.consignment = frozen.consignmentTotal;
      week.historyFrozen = true;
      if (week.initialPlanned == null && frozen.initialPlanned != null) {
        week.initialPlanned = frozen.initialPlanned;
      }
    }
  }
  for (const week of weeks) {
    const open = week.period === "past" ? week.actualOpenDemand : week.projectedOpenDemand;
    week.closingOpen = open ?? null;
    const need = week.sourceNeed;
    week.coverage = need != null && need > 0 && open != null ? (need - open) / need : null;
  }
  return weeks;
}

// lib/delivery-report.ts
function summarizeDeliveryPlan(payload) {
  const grouped = /* @__PURE__ */ new Map();
  for (const row of payload.rows) {
    const product = row.product.trim().toUpperCase();
    const item = grouped.get(product) ?? { product, demand: 0, delivered: 0, periodActual: 0, remaining: 0, total: 0, difference: 0, shortage: 0 };
    item.demand += row.orderQuantity;
    payload.weeks.forEach((week, index) => {
      const quantity2 = row.weeklyQuantities[index] ?? 0;
      if (week.kind === "plan") item.remaining += quantity2;
      if (week.kind === "actual" || week.kind === "actual-after-order") item.delivered += quantity2;
      if (week.kind === "actual" || week.kind === "actual-after-order" || week.kind === "actual-before-order") item.periodActual += quantity2;
    });
    grouped.set(product, item);
  }
  const rows = [...grouped.values()].map((row) => ({
    ...row,
    total: row.periodActual + row.remaining,
    difference: row.delivered + row.remaining - row.demand,
    shortage: Math.min(0, row.delivered + row.remaining - row.demand)
  }));
  const sum = (key) => rows.reduce((total, row) => total + row[key], 0);
  const demand = sum("demand"), shortage = sum("shortage");
  return {
    rows,
    demand,
    delivered: sum("delivered"),
    remaining: sum("remaining"),
    total: sum("total"),
    difference: sum("difference"),
    shortage,
    coverage: demand > 0 ? 1 + shortage / demand : null,
    types: {
      listed: rows.length,
      demand: rows.filter((r) => r.demand > 0).length,
      delivered: rows.filter((r) => r.delivered > 0).length,
      remaining: rows.filter((r) => r.remaining > 0).length,
      total: rows.filter((r) => r.total > 0).length,
      covered: rows.filter((r) => r.difference >= 0).length,
      surplus: rows.filter((r) => r.difference > 0).length,
      shortage: rows.filter((r) => r.shortage < 0).length
    }
  };
}
function buildDeliveryReport(inputSeed, result, range, today = factoryDateInput(), granularity, snapshot, manualDates = [], excludeHeld = false) {
  try {
    const seed = structuredClone(inputSeed);
    rollForwardUnfinishedProduction(seed, (Date.parse(`${today}T00:00:00Z`) - Date.UTC(1899, 11, 30)) / 864e5, { turning: false });
    assertPlanInputs(seed, []);
    for (const records of [result.batches, seed.wipLots ?? []]) {
      const ids = records.map((row) => row.id);
      if (ids.some((id) => !id) || new Set(ids).size !== ids.length) throw new Error("Teslimat hesab\u0131nda malzeme kimlikleri eksik veya tekrarl\u0131.");
    }
    for (const batch of result.batches) if (!Number.isSafeInteger(batch.quantity) || batch.quantity < 0) throw new Error(`${batch.product}: \u015Farj adedi ge\xE7ersiz.`);
    for (const lot of seed.wipLots ?? []) {
      const amounts = [lot.availableQuantity, lot.deliveredQuantity ?? 0, lot.scrappedQuantity ?? 0];
      if (amounts.some((n) => !Number.isSafeInteger(n) || n < 0) || lot.originalQuantity != null && amounts.reduce((a, b) => a + b, 0) > lot.originalQuantity)
        throw new Error(`${lot.workOrder || lot.product}: yar\u0131 mam\xFCl miktarlar\u0131 uzla\u015Fm\u0131yor.`);
    }
    const reconciled = reconcileTurningQueue(seed, result.batches);
    if (reconciled.length !== result.batches.length) throw new Error("\u015Earj kimlikleri \xE7ak\u0131\u015F\u0131yor; teslimat raporu do\u011Frulanamad\u0131.");
    let projected = result;
    let turningIssue = "";
    const blockedMachines = /* @__PURE__ */ new Map();
    if (seed.planNeedsRecalculation && result.batches.length) {
      try {
        projected = recalculateManualScenario(structuredClone(seed), structuredClone(result.batches));
      } catch {
        const batches = structuredClone(result.batches);
        for (const machine of seed.machines) {
          const queue = batches.filter((batch) => batch.machineId === machine.id && batch.status === "planned");
          if (!queue.length) continue;
          try {
            const recalculated = recalculateManualScenario({ ...structuredClone(seed), machines: [structuredClone(machine)] }, queue);
            for (const next of recalculated.batches) {
              const index = batches.findIndex((batch) => batch.id === next.id);
              if (index >= 0) batches[index] = next;
            }
          } catch (machineError) {
            blockedMachines.set(machine.id, machineError instanceof Error ? machineError.message : `${machine.id}: Torna tarihleri hesaplanamad\u0131.`);
            for (const batch of queue) {
              batch.start = 0;
              batch.end = 0;
            }
          }
        }
        projected = { ...result, batches };
      }
    }
    if (projected.batches.length !== result.batches.length) throw new Error("Teslimat hesab\u0131nda kay\u0131tl\u0131 \u015Farjlar korunamad\u0131.");
    for (const original of result.batches) {
      const next = projected.batches.find((b) => b.id === original.id);
      if (!next || next.quantity !== original.quantity || next.machineId !== original.machineId || next.product !== original.product)
        throw new Error("Teslimat hesab\u0131nda \u015Farj kimli\u011Fi veya miktar\u0131 korunamad\u0131.");
      if (blockedMachines.has(original.machineId)) continue;
      if ((original.locked || original.manuallyPlaced) && (Math.abs(next.start - original.start) > 1e-7 || Math.abs(next.end - original.end) > 1e-7))
        blockedMachines.set(original.machineId, `${original.workOrder || original.product}: g\xFCncel kapasite korunan yerle\u015Fimle uyu\u015Fmuyor. Yerle\u015Fimi inceleyin.`);
    }
    if (blockedMachines.size) projected = { ...projected, batches: projected.batches.map((batch) => batch.status === "planned" && blockedMachines.has(batch.machineId) ? { ...batch, start: 0, end: 0 } : batch) };
    if (turningIssue) projected = { ...result, batches: result.batches.map((batch) => batch.status === "planned" ? { ...batch, start: 0, end: 0 } : batch) };
    else projected = { ...projected, batches: projected.batches.map((batch) => batch.status === "planned" && (!Number.isFinite(batch.start) || !Number.isFinite(batch.end) || batch.start <= 0 || batch.end < batch.start) ? { ...batch, start: 0, end: 0 } : batch) };
    const readiness = buildDeliveryReadinessProjection(seed, projected, snapshot, result);
    if (turningIssue) for (const row of readiness.undated.filter((row2) => row2.source === "turning-plan")) row.reasons = [{ code: "turning-projection-blocked", message: turningIssue }];
    else if (blockedMachines.size) for (const row of readiness.undated.filter((row2) => row2.source === "turning-plan")) {
      const machineId = result.batches.find((batch) => batch.id === row.id)?.machineId;
      const message = machineId ? blockedMachines.get(machineId) : void 0;
      if (message) row.reasons = [{ code: "turning-projection-blocked", message }];
    }
    const dates = new Map(manualDates.map((input) => [input.id, input.date]));
    const excludedHeld = excludeHeld ? readiness.undated.filter((row) => row.onHold) : [];
    const pending = excludeHeld ? readiness.undated.filter((row) => !row.onHold) : readiness.undated;
    if (manualDates.length && (dates.size !== manualDates.length || dates.size !== pending.length || pending.some((row) => !dates.has(row.id)))) {
      throw new Error("Tarihi bekleyen i\u015Fler de\u011Fi\u015Fti. \xD6nizlemeyi yenileyin ve her i\u015Fe bir tarih girin.");
    }
    const manualForecasts = manualDates.length ? pending.map((row) => {
      const date = dates.get(row.id);
      if (!Number.isFinite(isoDateToSerial(date)) || date < today) throw new Error("Planlanan teslim tarihi i\xE7in bug\xFCn\xFC veya sonraki bir g\xFCn\xFC se\xE7in.");
      return { ...row, date };
    }) : [];
    const sources = {
      events: [...readiness.events, ...manualForecasts.map((row) => ({
        id: `manual:${row.id}`,
        product: row.product,
        quantity: row.quantity,
        readyAt: isoDateToSerial(row.date),
        source: "manual"
      }))],
      products: pending.map((row) => row.product),
      excludedLotIds: new Set(excludedHeld.map((row) => row.id))
    };
    let payload;
    let weeklyFallback = false;
    try {
      payload = buildDeliveryPlanPayload(seed, projected, range, today, sources, granularity, snapshot);
    } catch (error) {
      if (!(error instanceof DeliveryDayLimitError) || granularity || !seed.monthlyCustomerDemand) throw error;
      payload = buildDeliveryPlanPayload(seed, projected, range, today, sources, "weekly", snapshot);
      weeklyFallback = true;
    }
    const weeklySummary = seed.customerDemand ? deliveryChartWeeks(seed, payload, sources.events, today, snapshot) : void 0;
    return {
      ...weeklySummary ? { weeklySummary } : {},
      ...weeklyFallback ? { weeklyFallback } : {},
      ...summarizeDeliveryPlan(payload),
      ...readiness,
      ...excludedHeld.length ? { excludedHeld } : {},
      ...manualForecasts.length ? { manualForecasts } : {},
      undated: manualForecasts.length ? [] : pending,
      undatedQuantity: manualForecasts.length ? 0 : pending.reduce((sum, row) => sum + row.quantity, 0),
      payload,
      error: "",
      complete: pending.length === manualForecasts.length
    };
  } catch (error) {
    return {
      error: error instanceof Error ? error.message : "Teslimat bilgileri hesaplanamad\u0131.",
      payload: null,
      rows: [],
      events: [],
      undated: [],
      undatedQuantity: null,
      complete: false,
      demand: null,
      delivered: null,
      remaining: null,
      total: null,
      difference: null,
      shortage: null,
      coverage: null,
      types: null
    };
  }
}

// scripts/delivery-runtime.ts
try {
  const request = JSON.parse((0, import_node_fs.readFileSync)(0, "utf8"));
  const saved = request.seed;
  if (!saved || ![saved.orders, saved.products, saved.machines, saved.preferences].every(Array.isArray)) throw Error("Kay\u0131tl\u0131 plan \u015Femas\u0131 ge\xE7ersiz.");
  for (const key of ["orders", "products", "machines", "manualBatches", "wipLots", "productionHistory", "processOperationOverrides"]) {
    const rows = saved[key] ?? [];
    if (!Array.isArray(rows) || rows.length > 2e4) throw Error("Kay\u0131tl\u0131 plan boyutu veya \u015Femas\u0131 ge\xE7ersiz.");
  }
  for (const rows of [saved.wipLots ?? [], saved.productionHistory ?? []]) {
    const ids = rows.map((row) => row.id);
    if (ids.some((id) => !id) || new Set(ids).size !== ids.length) throw Error("Malzeme kimlikleri eksik veya tekrarl\u0131.");
  }
  if (!/^\d{4}-\d{2}-\d{2}$/.test(request.today)) throw Error("Hesaplama tarihi ge\xE7ersiz.");
  const seed = request.composedDraft === true ? saved : planningCalculationView(saved);
  const result = scenarioResultFromBatches(seed, seed.manualBatches ?? []);
  if (request.basis !== void 0 && request.basis !== "route") throw Error("Rapor hesab\u0131 ge\xE7ersiz.");
  if (request.granularity !== void 0 && !["weekly", "daily"].includes(request.granularity)) throw Error("Rapor d\xF6nemi ge\xE7ersiz.");
  process.stdout.write(JSON.stringify(buildDeliveryReport(seed, result, request.range, request.today, request.granularity, request.turningSnapshot, request.manualDates, request.excludeHeld === true)));
} catch {
  process.stdout.write(JSON.stringify({ error: "Kay\u0131tl\u0131 \xFCretim verisi teslimat hesab\u0131 i\xE7in do\u011Frulanamad\u0131.", payload: null, complete: false, rows: [], events: [], undated: [], undatedQuantity: null }));
}
