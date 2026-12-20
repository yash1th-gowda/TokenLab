# TokenLab

TokenLab is a Python 3.11+ offline laboratory for statistical token analysis,
cryptographic demonstrations, and fictional redemption-system behavior. All
bundled records are synthetic. Redemption data exists only in memory; this
project does not connect to external systems, guess codes, or submit tokens.

## Setup and run

From this directory, install the declared dependencies:

```powershell
python -m pip install -r requirements.txt
```

From the workspace parent directory, launch the menu:

```powershell
python -m TokenLab.main
```

Run tests from the workspace parent directory:

```powershell
python -m pytest -q TokenLab\tests
```

## Dataset and Monte Carlo inputs

The bundled source is `data/sample_codes.txt`: it contains seven manually
authored, fictional samples, each exactly 12 uppercase-alphanumeric characters.
The file does not record a research-derived reason for length 12; the values
are fixed-size demonstration examples. They are separate from the CSPRNG demo
and from any user-supplied research file.

To analyze a local file instead, pass one sample per line:

```powershell
python -m TokenLab.main --dataset "C:\path\to\research-samples.txt" --iterations 100000 --seed 42
```

The loader rejects empty datasets, inconsistent lengths, and characters outside
`A-Z` and `0-9`. A missing or invalid file is reported as an error; bundled
synthetic samples are never substituted. Exports are separated by source kind
and full SHA-256 digest of normalized samples, then written into unique run
directories; repeat runs preserve earlier reports. By default, reports are
stored outside the installed package:

- Windows: `%LOCALAPPDATA%\TokenLab\reports`
- macOS: `~/Library/Application Support/TokenLab/reports`
- Linux: `$XDG_DATA_HOME/tokenlab/reports`, or `~/.local/share/tokenlab/reports`

Set `TOKENLAB_REPORT_DIR` to configure the directory, or pass
`--output-dir PATH` to one invocation. The command-line option takes precedence
over the environment variable. Direct CSV, JSON, and PNG report writers refuse
to replace existing files unless called with `overwrite=True`.

The Monte Carlo null hypothesis is that each character is an independent,
uniform draw from the selected alphabet, with observed record lengths held
fixed. The reported p-value uses the add-one correction; uncertainty includes
an approximate standard error and a 95% Wilson interval for the raw simulated
exceedance rate. Results are exploratory: the test covers only pooled maximum
character frequency, ignores positional structure, applies no multiple-test
correction, and cannot establish cryptographic unpredictability or production
security. The approximate standard error is marked unavailable when every
iteration exceeds the observed statistic; the Wilson interval is still reported.
A p-value below 0.05 is described as nominal evidence against this specified
null, not as proof of a secure or insecure generator. If the 95% Wilson
interval overlaps the 0.05 threshold, the result is explicitly described as
inconclusive at the available simulation resolution.

## Cryptographic demonstrations and limitations

For independent uniform characters, the theoretical maximum entropy is
`token_length * log2(alphabet_size)` bits. With the 36-character uppercase
alphanumeric alphabet, 12 characters provide about 62.0 bits and 14 provide
about 72.4 bits. The bundled 12-character samples are fixed fictional examples,
not output from a secure generator. The 14-character CSPRNG example is an
educational demonstration, not a production recommendation: real systems must
choose lengths and operational controls for their threat model, expiry,
rate-limiting, storage, and recovery requirements.

The Mersenne Twister and UUIDv1 examples are educational only; neither should
be treated as a secure token-generation method. UUIDv5 is deterministic: the
same namespace and name always produce the same UUID, so it is unsuitable for
generating secret tokens. UUIDv4 is random, but this demonstration alone is not
a complete production token design. HMAC keys in the CLI example are generated
ephemerally and are never hardcoded. All cryptographic examples are offline
demonstrations rather than production recommendations.
