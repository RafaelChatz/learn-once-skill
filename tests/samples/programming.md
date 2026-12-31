# Sample: a fixed bug

Prompt: "Help me remember this bug I just fixed."

> Our Java order check worked in every test but failed in production. It compared two ids with `==`:
>
> ```java
> Integer a = order.getCustomerId();
> Integer b = invoice.getCustomerId();
> if (a == b) { approve(); }
> ```
>
> Test ids were small numbers. Real ids were in the thousands, so the check was false even for equal ids. We changed it to `a.equals(b)`.

## A good result

- 3-6 cards, with the basics: what `==` compares for objects, and how to compare them correctly
- One explains why it worked with small numbers: Java caches boxed `Integer` values from -128 to 127, so small ids were the same object
- One starts from the symptom ("equal ids compare as false, but only for large values")
- The range is pointed out as a fact added by Claude, since the note doesn't give it
- Bonus: `a.equals(b)` fails when `a` is null, `Objects.equals(a, b)` doesn't
- Nothing about orders, invoices or this company
