// SMT language demo 1: declarations, arithmetic, I/O
// SMT = Suleman, M. Sumair, Hafiz Taha
SULEMAN hello

  INT a = 10;
  INT b = 4;
  SUMAIR("sum   = ", a + b);      // 14
  SUMAIR("diff  = ", a - b);      // 6
  SUMAIR("prod  = ", a * b);      // 40
  SUMAIR("div   = ", a / b);      // 2   (integer division)
  SUMAIR("mod   = ", a % b);      // 2

  FLOAT f = 3.5;
  SUMAIR("float = ", f);

  STR name = "Suleman";
  STR team  = "Sumair and Taha";
  SUMAIR("hello ", name, " with ", team);

  BOOL ok = TRUE;
  IF (ok AND a > b) {
    SUMAIR("condition true");
  } OTHERWISE {
    SUMAIR("condition false");
  }

  TAHA
