// SMT language demo 2: functions, recursion, if-else, loops
SULEMAN fact

  FUNCTION INT factorial(INT n) {
    IF (n <= 1) {
      RETURN 1;
    }
    RETURN n * factorial(n - 1);
  }

  FUNCTION INT sum_to(INT n) {
    INT total = 0;
    FOR (INT i = 1; i <= n; i = i + 1) {
      total = total + i;
    }
    RETURN total;
  }

  INT n = 5;
  SUMAIR("factorial(", n, ") = ", factorial(n));
  SUMAIR("sum 1..", n, " = ", sum_to(n));

  INT k = 1;
  WHILE (k <= 6) {
    SUMAIR("k = ", k);
    k = k + 1;
  }

  INT d = 0;
  DO {
    d = d + 1;
    SUMAIR("do-while d = ", d);
  } WHILE (d < 3);

  TAHA
