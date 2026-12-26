SULEMAN edge
  INT a[3] = {1, 2, 3};
  a[0] += 10;
  a[1] *= 2;
  SUMAIR("a0=", a[0], " a1=", a[1]);

  INT x = 5;
  {
    INT x = 99;
    SUMAIR("shadow x = ", x);
  }
  SUMAIR("outer x = ", x);

  STR color = "red";
  SWITCH (color) {
    CASE "red": SUMAIR("stop");
    CASE "blue": SUMAIR("go");
    DEFAULT: SUMAIR("other");
  }

  BOOL t = TRUE;
  IF (NOT t OR (x > 3 AND x < 10)) {
    SUMAIR("logic ok");
  }

  FUNCTION FLOAT half(FLOAT v) {
    RETURN v / 2;
  }
  SUMAIR("half = ", half(7.0));

  CHAR c = 'A';
  IF (c == 'A') {
    SUMAIR("char A");
  }

  INT i = 0;
  WHILE (i < 3) {
    i += 1;
  }
  TAHA
