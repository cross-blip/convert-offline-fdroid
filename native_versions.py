"""Translate public Native release versions to per-ABI Android version codes."""
import re

ABI_ORDER = ("armeabi-v7a", "arm64-v8a", "x86_64")
ABI_SETS = {None: frozenset(ABI_ORDER), **{abi: frozenset({abi}) for abi in ABI_ORDER}}


def ordinal(version):
    if not isinstance(version, str) or not re.fullmatch(r"0\.[1-9][0-9]*", version):
        raise ValueError(f"Unexpected Native version: {version!r}")
    return int(version[2:])


def codes(number):
    if not 1 <= number <= 21000000:
        raise ValueError("Native release number out of range")
    if number <= 12:
        return {number: None}
    return {number * 100 + offset: abi for offset, abi in enumerate((None, *ABI_ORDER))}


def asset_name(version, abi):
    return f"Convert-Offline-Native-{version}{'-' + abi if abi else ''}.apk"


def source_asset(manifest):
    version = manifest["versionName"]
    abi = codes(ordinal(version))[manifest["versionCode"]]
    if frozenset(manifest.get("nativecode", ())) != ABI_SETS[abi]:
        raise ValueError(f"Wrong signed ABI set for {version}, code {manifest['versionCode']}")
    return asset_name(version, abi)
