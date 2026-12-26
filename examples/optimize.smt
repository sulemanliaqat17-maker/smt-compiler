// SMT language demo 5: optimization showcase
// constant folding: 2 + 3 * 4  -> 14   (via optimizer)
// dead code: 'unused' is removed by Phase 6
SULEMAN optimize

  INT a = 2 + 3 * 4;      // folded to: a = 14
  INT unused = 10 * 5;    // never read -> dead code eliminated
  INT b = a + 1;

  IF (b == 15 AND a == 14) {
    SUMAIR("optimizer works: a = ", a, " b = ", b);
  } OTHERWISE {
    SUMAIR("unexpected");
  }

  TAHA
