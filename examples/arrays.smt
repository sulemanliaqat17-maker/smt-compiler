// SMT language demo 3: arrays + switch-case + nested if
SULEMAN arrays

  INT marks[5] = {90, 85, 78, 92, 88};
  INT total = 0;

  FOR (INT i = 0; i < 5; i = i + 1) {
    total = total + marks[i];
  }
  SUMAIR("total   = ", total);
  SUMAIR("average = ", total / 5);

  marks[0] = 95;
  SUMAIR("first   = ", marks[0]);

  INT score = 85;
  IF (score >= 90) {
    SUMAIR("grade A");
  } OTHERWISE {
    IF (score >= 80) {
      SUMAIR("grade B");
    } OTHERWISE {
      SUMAIR("grade C");
    }
  }

  INT day = 3;
  SWITCH (day) {
    CASE 1: SUMAIR("Monday");
    CASE 2: SUMAIR("Tuesday");
    CASE 3: SUMAIR("Wednesday");
    DEFAULT: SUMAIR("some other day");
  }

  TAHA
