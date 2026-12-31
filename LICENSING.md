# Licensing and provenance

## Qwen v1.3.1 · Linux ARM64 and AMD64

Only the application layer changes. The [GHCR package](https://github.com/users/dfritz603-afk/packages/container/package/sovereign-ai-in-a-box-public) uses the same v1.3.0 Rocky base image, Qwen GGUF, BGE files and dependencies. Follow the [judge guide](JUDGE.md) for setup.

See [component notices](release/1.3.0/NOTICE), `/app/licenses/` in each image for inventories and the installed Python distributions for package notices. [v1.3.0 Rocky-9-sources.tar](https://github.com/dfritz603-afk/sovereign-ai-in-a-box/releases/download/v1.3.0/Rocky-9-sources.tar) contains the corresponding Rocky source RPMs for GPL-family and MPL entries (SHA-256 `9497ba9c7fa7157a5ba97d46165a40ccf846ae2bd370ac6c2bfb6bfb57f39649`). The v1.3.0 container build recipe is [separate from the application tag](https://github.com/dfritz603-afk/sovereign-ai-in-a-box/tree/849a5a90f09e77a78cc966039281be2d77ec4957/release/1.3.0). No VM disk is distributed.

## Earlier Qwen RC3 · local evaluation only, not the GHCR build

The build recipes use [Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507/tree/cdbee75f17c01a7cc42f958dc650907174af0554) and [Unsloth's Q4_K_M quantization](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/tree/a06e946bb6b655725eafa393f4a9745d460374c9). See the upstream [Apache 2.0 text](app/Qwen-LICENSE). The expected GGUF SHA-256 is `3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597`. The recipes replace the Llama GGUF and retain base notices for provenance. This historical RC3 build is not distributed. The public v1.3.0 image above uses a separate runtime. Review all component, attribution, modification and source obligations separately before redistributing a built image. Model licensing does not cover the whole appliance.

## Earlier releases · Built with Llama

The public v1.2.0 appliance contains separately licensed components. This document records the notices shipped with that image. It does not grant new rights or assign a single license to the image, this repository, or the source exported under `app/`.

## Forge and the application

Dan Fritz developed Forge separately. The appliance bundles its `scout-runtime` package under `/app/fresh/test_agent/_vendored/scout_runtime/`, including `sovereign/`. The [runtime notice](release/1.2.0/Forge-Runtime-LICENSE) is MIT, copyright (c) 2026 Dan Fritz. Its SHA-256 matches both the file in the image and Forge’s `packages/scout-runtime/LICENSE`. This verifies the notice, not the revision or authorship of every bundled file.

Keep the copyright and permission notice with copies or substantial portions of the MIT software, including exports of covered code. The README’s older “Do not redistribute the private runtime” warning does not describe the MIT terms for this component. Conversely, the runtime notice does not license the separate Forge builder, unrelated application code, or the appliance as a whole. Check the terms for anything else you plan to redistribute.

## What ships in `/app/licenses/`

| File | Scope |
| --- | --- |
| `Forge-Runtime-LICENSE` | Forge runtime — MIT |
| `Tokenizers-LICENSE` | Hugging Face Tokenizers v0.22.2 — [Apache License 2.0](release/1.2.0/Tokenizers-LICENSE), not a license for model data |
| `BGE-LICENSE` | BGE Small — MIT, copyright (c) 2022 staoxiao |
| `Llama-LICENSE` and `Notice` | Llama 3.2 Community License Agreement and Meta attribution for Llama 3.2 3B Instruct. Preserve the notice and review the agreement’s use and redistribution conditions. |
| `inventory.txt` | [Python distributions and RPMs](release/1.2.0/inventory.txt), not a complete license audit |

The Tokenizers notice and inventory also match the release files by SHA-256. See the [model list](release/1.2.0/models.md). These checks cover the installed files, not earlier builds or every dependency’s obligations.

## Image metadata

The [v1.2.0 Containerfile](release/1.2.0/Containerfile) sets the version but inherits `org.opencontainers.image.licenses`:

```text
LicenseRef-Llama-3.2 AND MIT AND LicenseRef-Proprietary AND BSD-3-Clause
```

The label does not identify which files `LicenseRef-Proprietary` describes. It neither establishes that the runtime is proprietary nor accounts for the Apache-2.0 notice above. The separate `license=BSD-3-Clause` label accompanies Rocky Linux base metadata, not an appliance-wide grant.

The public v1.2.1 [source rebuild](app/build.sh) explicitly unsets both ambiguous inherited labels, points to `/app/licenses/` and checks the final metadata. This changes neither the original published v1.2.0 image nor anyone’s rights. Before adding an aggregate SPDX expression, map every `LicenseRef` to specific components and license texts in the release inventory.

To inspect the local v1.2.0 image without starting the model:

```sh
id=ff54a8daaee6bbf8a4e3742f5d36d836ade10690b55b6d25f4c9f6e8860e00ab
podman image inspect "$id" --format '{{json .Config.Labels}}'
podman run --rm --network none --pull never --entrypoint /bin/sh "$id" \
  -c 'sha256sum /app/licenses/*'
```
