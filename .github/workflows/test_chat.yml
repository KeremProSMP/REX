
name: REX Chat Test

on:
  workflow_dispatch:

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 30

    steps:
      - name: REX deposunu indir
        uses: actions/checkout@v4

      - name: Python kur
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: PyTorch kur
        run: |
          python -m pip install --upgrade pip
          python -m pip install --no-cache-dir torch

      - name: REX modelini eğit
        run: python model/train.py

      - name: REX ile sohbet et
        run: |
          printf "Merhaba REX!\n/cikis\n" | python model/chat.py
