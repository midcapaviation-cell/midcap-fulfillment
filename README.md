# Midcap Aviation: automatic custom-order fulfillment

This repo handles personalized Etsy orders (Home Field tee/hoodie, Your Plane tee/hoodie/trucker) with no AI involved.
Every 30 minutes GitHub Actions checks Printful store `19242959` for **draft** orders. Printful imports Etsy personalized orders as drafts marked "Requires personalization". For each new draft the script:

1. Reads the buyer's personalization from the Printful order item first (live Etsy orders arrive as e.g. "Personalization: Home airport code: KVAD") and strips the Etsy prompt labels ("Personalization:", "Home airport code:", "Tail number:", "Plane profile:", ...) before calling the generator. Leaving "Home airport code:" in the note made process_order.py read CODE as a second airport and flag NEEDS REVIEW. If Printful doesn't include it, the script reads the matching Etsy "You made a sale" email in `midcapaviation@gmail.com` (Gmail IMAP), matched by the Etsy order ID (`external_id`).
2. Runs the existing generator `print-files/process_order.py`. Anything unclear (bad tail number, unknown airport, missing wing type, restricted names, and so on) becomes **NEEDS REVIEW**.
3. Builds the shifted back print for tees and hoodies with the safe downward shift used for the approved Printful templates: shift = min(780, 4800 - 76 - bbox[3]). The art moves about 2.1-2.6 in lower, and the MIDCAP AVIATION line at the bottom is never clipped (for example KVAD: bbox bottom 4095, shift 629 px = 2.10 in, bottom ends at row 4724). Truckers use the 1770 x 600 embroidery PNG unchanged. Before the shift, Your Plane tee and hoodie backs (high-wing and low-wing, Navy and Sand) get the same MIDCAP AVIATION maker's-mark line as the approved listing backs. The trucker embroidery gets no maker's mark.
4. Puts the PNG at a public URL, adds it to the Printful file library, and updates the draft item (`PUT /orders/{id}`). The front chest mark and right-sleeve flag already on the draft are kept. If the draft has no front file, the chest mark is added from the library (Navy `1155314145`, Sand `1155314151`).
5. Emails `ALERT_EMAIL`.

The generated file name starts with `AUTO_PROCESSED_`. A draft that already has such a file is skipped, so an order is never processed twice, even if the saved state is lost.

## AUTO_CONFIRM

| Value | What happens |
|---|---|
| `false` (default) | The file is attached and the order **stays a draft**. You get a **Proof Ready** email with the proof image, the buyer's text, and a link to the draft. Send the proof to the buyer, and click **Confirm order** in Printful once they approve. This matches the 1-business-day buyer proof. |
| `true` | The file is attached and the order is **confirmed automatically** (`POST /orders/{id}/confirm`). You get a "Confirmed" email. Only use this if you drop the buyer-proof step. |

If an order is **NEEDS REVIEW**, or anything fails, you get a **NEEDS REVIEW** email with the order ID, the buyer's text, and the reason. The Printful draft is left untouched. That draft is not re-checked or re-emailed unless you run the workflow manually with **retry_review**.

## One-time setup

1. Create a GitHub repository and push the contents of this folder to it.
   **The repository must be public** if you use the default file hosting (see below). It contains only print scripts and art, no secrets. If you don't want a public repository, use `FILE_HOST=url-template`.
2. In the repository, go to **Settings → Secrets and variables → Actions** and add these **secrets**:

   | Secret | Value |
   |---|---|
   | `PRINTFUL_API_TOKEN` | Printful private token with Orders and Files access for the store |
   | `PRINTFUL_STORE_ID` | `19242959` |
   | `GMAIL_USER` | `midcapaviation@gmail.com` |
   | `GMAIL_APP_PASSWORD` | A Google App Password for that account (needs 2-Step Verification; turn on IMAP in Gmail) |
   | `ALERT_EMAIL` | `midcapaviation@gmail.com` |
   | `AUTO_CONFIRM` | `false` |

3. In Printful, go to **Settings → Store settings → Orders → Etsy store** and make sure **Import personalized orders as drafts** is checked.
4. Open the **Actions** tab, choose **Fulfill personalized Printful orders**, and click **Run workflow** with **dry_run** checked to confirm the workflow runs. Then run it once without dry_run and check the log.

## How the print file gets to Printful

Printful's API does not accept uploaded bytes. `POST /files` and the order `files` entries take a **public URL**, and Printful downloads the file from it.

- `FILE_HOST=github-release` (default): the PNG is uploaded as an asset of the release `print-files` in this repository. The script uses its `browser_download_url`, checks that the URL returns the same PNG, and then passes it to Printful. Release assets can be downloaded without signing in **only if the repository is public**. If the repository is private, the run stops before touching any order and reports why.
- `FILE_HOST=url-template`: set the repository variable `FILE_URL_TEMPLATE` (for example `https://files.example.com/orders/{filename}`). Optionally set the secret `FILE_UPLOAD_CMD`, a shell command that uploads the file. It receives `FILE_PATH`, `FILE_NAME` and `ORDER_ID`.

The URL has to stay reachable until Printful has downloaded the file. Printful processes files in the background, and the script waits until the file status is `ok`.

## Local dry run

```bash
pip install -r requirements.txt
npm install @resvg/resvg-js
sudo apt-get install -y poppler-utils
export NODE_PATH=$PWD/node_modules
python fulfill_orders.py --dry-run            # uses samples/mock_orders.json
```

The dry run makes no Printful, Gmail, or upload calls. It writes the generated files, the proof images, and the Printful update payloads it would send to `out/` (`out/summary.json`). The first Home Field run downloads the FAA chart data into `print-files/templates/cache/`.

## Files

- `fulfill_orders.py`: the fulfillment script
- `print-files/`: `process_order.py` and the generators, fonts, profile data, chest marks and sleeve flags it needs
- `ads/front-mark-v2/`: the left-chest mark source used by `left_chest.py`
- `samples/mock_orders.json`: mock Printful drafts for the dry run
- `.github/workflows/fulfill-orders.yml`: runs every 30 minutes and on manual runs
