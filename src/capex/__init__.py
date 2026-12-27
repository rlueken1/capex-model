"""Capacity expansion model (formulation F-0.10 is a superset of F-0.9, which is a superset of F-0.8, which is a superset of F-0.7, which is a superset of F-0.6, F-0.5, F-0.4, F-0.3 and F-0.2)."""

FORMULATION_VERSION = "F-0.10"                                   # fingerprint component: the formulation the code implements (8.10)
ACCEPTED_FORMULATIONS = ("F-0.2", "F-0.3", "F-0.4", "F-0.5", "F-0.6", "F-0.7", "F-0.8", "F-0.9", "F-0.10")    # case.yaml formulation_version values the loader reads
DCPF_FORMULATIONS = ("F-0.3", "F-0.4", "F-0.5", "F-0.6", "F-0.7", "F-0.8", "F-0.9", "F-0.10")        # tx.model = dcpf requires one of these case versions
F04_FORMULATIONS = ("F-0.4", "F-0.5", "F-0.6", "F-0.7", "F-0.8", "F-0.9", "F-0.10")                  # F-0.4 inputs (link_type, tx.dc_links, audit_profile) need one
F05_FORMULATIONS = ("F-0.5", "F-0.6", "F-0.7", "F-0.8", "F-0.9", "F-0.10")                        # F-0.5 inputs (ts.*, storage.inter_period, remainder) need one
F06_FORMULATIONS = ("F-0.6", "F-0.7", "F-0.8", "F-0.9", "F-0.10")                           # F-0.6 inputs/outputs (build certificates, formulation 3.1) need one
F010_FORMULATIONS = ("F-0.10",)                                       # F-0.10 amendment 1: TIE_AT_BOUND price interval (formulation 4)
F07_FORMULATIONS = ("F-0.7", "F-0.8", "F-0.9", "F-0.10")                           # F-0.7 inputs (ts.shoulder.*, formulation 7.1.3a) need one
SCHEMA_VERSION = "S-0.1"
