"""Capacity expansion model (formulation F-0.6 is a superset of F-0.5, F-0.4, F-0.3 and F-0.2)."""

FORMULATION_VERSION = "F-0.6"                                   # fingerprint component: the formulation the code implements (8.10)
ACCEPTED_FORMULATIONS = ("F-0.2", "F-0.3", "F-0.4", "F-0.5", "F-0.6")    # case.yaml formulation_version values the loader reads
DCPF_FORMULATIONS = ("F-0.3", "F-0.4", "F-0.5", "F-0.6")        # tx.model = dcpf requires one of these case versions
F04_FORMULATIONS = ("F-0.4", "F-0.5", "F-0.6")                  # F-0.4 inputs (link_type, tx.dc_links, audit_profile) need one
F05_FORMULATIONS = ("F-0.5", "F-0.6")                           # F-0.5 inputs (ts.*, storage.inter_period, remainder) need one
F06_FORMULATION = "F-0.6"                                       # F-0.6 cases write the build certificates (formulation 3.1)
SCHEMA_VERSION = "S-0.1"
