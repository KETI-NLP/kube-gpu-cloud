"""Pinned public ELF DATA oracle for private MQI register recipes.

Full function bytes and relocations are checked by the existing queue-window
oracle, including the portMemSet/free tail chain. This is NOT a proof of every
allocator target, successful firmware queue creation or absent reset paths.
"""

import argparse
import json
from pathlib import Path

from gpu_platform_agent import gsp_queue_incarnation_program as program

from scripts.verify_gsp_queue_window_abi import verify as verify_window

RECIPES = (
    (0, 68, 0, 32),
    (0, 460, 23, 0),
    (0, 576, 23, 0),
    (0, 1164, 23, 0),
    (1, 40, 20, 32),
    (1, 124, 20, 32),
    (2, 356, 19, 0),
)


def verify(path):
    prior = verify_window(path)
    if program.SITES != RECIPES:
        raise ValueError("public-queue-incarnation-ABI")
    return dict(
        public_module_sha256=prior["public_module_sha256"],
        complete_function_hashes=prior["functions"],
        call_edges=prior["call_edges"],
        private_MQI_register_recipes=RECIPES,
        new_kernel_memory_reads=0,
        new_PID_reads=0,
        MQI_dereference_or_export=False,
        collection_MQI_offset=32,
        successful_queue_initialization_proven=False,
        allocator_callback_dispatch_is_indirect=True,
        exhaustive_lifecycle_or_queue_birth_proven=False,
        physical_or_accounting_authority=False,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("public_module", type=Path)
    print(json.dumps(verify(parser.parse_args().public_module), sort_keys=True))
