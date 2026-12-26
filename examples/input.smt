// SMT language demo 4: input (READ) + output (SUMAIR)
SULEMAN inputdemo

  INT x;
  INT y;
  READ(x);
  READ(y);

  SUMAIR("x = ", x, " y = ", y);
  SUMAIR("x + y = ", x + y);

  IF (x > y) {
    SUMAIR("x is bigger");
  } OTHERWISE {
    IF (y > x) {
      SUMAIR("y is bigger");
    } OTHERWISE {
      SUMAIR("both equal");
    }
  }

  TAHA
