# VANTAGE

**See the position. Understand the game.**

VANTAGE is a single-file chess analysis tool. Open `index.html` in a browser or host it with GitHub Pages. No install, build step or network access is needed.

## Modes

- **Analysis**: play legal moves for both sides (click or drag), or set up any position with the editor. The engine shows the best move with an arrow, a plain-language explanation (what it threatens and what it leaves undefended, from the board), the principal variation, an evaluation bar, an expected reply and up to three candidate moves. Nothing is ever played unless you press *Play this move* (or *Play out*). An **Opponent strength** slider (100-3000 Elo) sets how strongly the expected reply is modelled and how both sides move when you press *Play out 20 moves*; the best-move recommendation itself always uses the full-strength engine.
- **Practice**: play the computer as White or Black at 100-3000 Elo with five styles (Balanced, Positional, Aggressive, Defensive, Tactical). The computer moves only on its turn, exactly once. Hints are off. Styles and strength only affect this mode; analysis always uses the full-strength engine.
- **Game Review**: paste a PGN (or use the sample), analyse every position and see each move rated Best / Excellent / Good / Inaccuracy / Mistake / Blunder, with the engine's preferred move, evaluation before and after, loss, a suggested improvement, a summary and an evaluation graph. The method is written under the summary; the accuracy figure is a VANTAGE estimate.
- **Saved**: saved positions and recently analysed positions (stored in your browser only).

Also: move history with click-to-jump and undo/redo, board flip, FEN import/export, PGN import/export, opening names for common lines, five board themes plus two more, light/dark theme, keyboard shortcuts (arrows, Enter/Space, F) and a built-in self-test (Settings > Run self-test).

## How the game state works

Each mode has one game record (list of positions and moves) and a current index. Every move goes through one function that checks it against the legal moves of the current position, appends the new position and switches the turn. The board, turn indicator, history, FEN and PGN are all drawn from that record. Engine answers carry the position they were computed for and are discarded if the position has changed; engine moves are re-validated as legal before they are played.

## The engine

"VANTAGE Core" is written from scratch in JavaScript and runs in a Web Worker: 0x88 board, legal move generation, iterative deepening with aspiration windows, principal variation search, quiescence search, a transposition table with Zobrist hashing, null-move pruning, reverse futility and futility pruning, late-move pruning and reductions, check extensions, killer and history ordering, repetition detection. The evaluation counts material, piece placement, bishop pair, passed / doubled / isolated pawns, rooks on open files, king cover and a small tempo bonus.

It is **not** Stockfish and is much weaker than modern engines. Measured against the previous VANTAGE version at 80 ms per move it scored 13 wins, 10 draws and 5 losses over 28 games across two runs (a small sample, so treat it as "clearly better than before", not a rating). In 1.5 s it searches 1-2 plies deeper than before on the test positions. Strength levels in Practice are approximate and have not been calibrated against rated opponents.

## Pieces

The default pieces are the classic Cburnett set (Colin M. L. Burnett), embedded in `index.html`, so nothing needs downloading. Two simpler drawn sets are available in Settings. See `THIRD_PARTY_LICENSES.md` for the credit and licensing notes.

## Tests

`tests/test_vantage.py` drives the page in Chromium (Playwright) and covers turn handling in both modes, computer as White and Black, playing the recommended move by hand, duplicate and stale engine answers, undo/redo, castling, en passant, promotion, checkmate, stalemate, analysis never auto-playing, touch and drag input, layout overflow at three widths and Game Review. Run:

    pip install playwright && playwright install chromium
    python3 tests/test_vantage.py

## Fair play

VANTAGE is for study, practice, puzzles and post-game review. Do not use it for help in live or rated games against other people. It has no hidden mode and nothing designed to avoid fair-play detection.

## Known limits

- The engine is much weaker than Stockfish; explanations come from simple board checks, not deep understanding.
- No clocks in Practice; draws by repetition and insufficient material are only partly detected.
- Moving a piece while looking at an earlier position replaces the later moves (no variation tree yet).
- Stockfish and neural evaluation are not integrated; the engine runs behind a small message interface so they could be added.

## License

MIT, see `LICENSE`.
