import pathlib
import re
import subprocess
import tempfile
import unittest


class TestRmAllocTraceSize(unittest.TestCase):
    def test_alloc_size(self):
        root = pathlib.Path(__file__).resolve().parents[2]
        source = root / "kernel-open/nvidia/rmapi_node.c"

        text = source.read_text()

        match = re.search(
            r"^static u64 nv_rs_rmapi_alloc_size\(.*?^\}",
            text,
            re.M | re.S,
        )
        self.assertIsNotNone(
            match,
            "nv_rs_rmapi_alloc_size() not found",
        )

        function = match.group(0)

        harness = r"""
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>

typedef uint8_t u8;
typedef uint32_t u32;
typedef uint64_t u64;

""" + function + r"""

int main(void)
{
    _Alignas(8) u8 p[128] = {0};
    u64 value = 4146069504ULL;

    memcpy(p + 64, &value, sizeof(value));

    printf("%llu\n",
        (unsigned long long)nv_rs_rmapi_alloc_size(0x40, p, 128));

    printf("%llu\n",
        (unsigned long long)nv_rs_rmapi_alloc_size(0x3e, p, 72));

    printf("%llu\n",
        (unsigned long long)nv_rs_rmapi_alloc_size(0x40, p, 71));

    printf("%llu\n",
        (unsigned long long)nv_rs_rmapi_alloc_size(0x40, NULL, 0));

    printf("%llu\n",
        (unsigned long long)nv_rs_rmapi_alloc_size(0xc56f, p, 128));

    return 0;
}
"""

        expected = [
            4146069504,
            4146069504,
            0,
            0,
            0,
        ]

        with tempfile.TemporaryDirectory() as tmp:
            tmpdir = pathlib.Path(tmp)
            c_file = tmpdir / "test.c"
            executable = tmpdir / "test"

            c_file.write_text(harness)

            subprocess.run(
                [
                    "cc",
                    "-Wall",
                    "-Werror",
                    "-std=c11",
                    str(c_file),
                    "-o",
                    str(executable),
                ],
                check=True,
            )

            result = subprocess.run(
                [str(executable)],
                capture_output=True,
                text=True,
                check=True,
            )

        actual = [
            int(line)
            for line in result.stdout.splitlines()
        ]

        self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
