# Constraint-Aware LLM Agent 実装概要（初学者向け）

この文書は、Constraint-Aware LLM Agent が「何をしているか」をできるだけやさしく説明するためのものです。  
細かい実装の話よりも、全体の流れをつかむことを目的にしています。

## Constraint-Aware LLM Agent とは

Constraint-Aware LLM Agent は、ユーザーの自然文の依頼を受け取り、そのまま実行してよいかを確認し、必要に応じて言い換えや調整を行う仕組みです。  
たとえば「部屋を涼しくして」と言われたときに、単純に命令を出すのではなく、今の温度や安全性、他の条件を見ながら適切に判断します。

## どんな流れで動くか

動きは大きく 3 つの段階に分かれています。

1. 理解する
   - ユーザーの発言を読み取り、何をしたいのかを整理します。
   - デバイス名や操作内容、環境の情報を集めます。

2. 制約を確認する
   - 危険な操作ではないかを確認します。
   - 望ましくない操作や、文の意味が矛盾していないかも見ます。
   - 問題があれば、そのまま実行せずに止めたり、直したりします。

3. 調整する
   - そのままでは実行しにくい場合、別のやり方を提案します。
   - もっとよい候補があれば比較して、最終的な案を決めます。

## フォルダごとの役割

- `src/cila/`: 実際に動く本体です。
- `tests/`: ちゃんと動くかを確かめる場所です。
- `examples/`: 使い方の例です。
- `docs/`: 説明書です。
- `ev/`: 評価実験を回すための場所です。
- `evaluation/`: 評価結果をまとめたり分析したりする場所です。

## 実装のイメージ

Constraint-Aware LLM Agent は、中央の記憶台のような仕組みを使って、各機能が順番に情報を受け渡します。  
各担当は別々に動きますが、結果を共有しながら最後の判断まで進みます。

## 何を覚えておけばよいか

- まず「理解 → 制約確認 → 調整」の 3 段階で動く。
- 直接実行するだけではなく、安全性や意味の整合性を見ている。
- `src/cila/` が本体、`tests/` が確認、`docs/` が説明、`evaluation/` が分析担当。

## 関連ドキュメント

- 詳細な全体構造: [docs/src_overview/README.md](README.md)
- Phase 1 の説明: [docs/src_overview/round1_understanding_detail.md](round1_understanding_detail.md)
- 制約ツールの説明: [docs/src_overview/constraint_tool_calling_detail.md](constraint_tool_calling_detail.md)
- Phase 3 の説明: [docs/src_overview/phase3_optimization_detail.md](phase3_optimization_detail.md)
