# Transcript: "Window functions in ten minutes" (conference talk, automatic captions)

[0:40] so think of it as looking through a window at the neighbour rows while you keep your own row
[2:10] sum of amount over order by day gives you a running total, that's the classic
[3:30] and when you add order by the default frame is rows between unbounded preceding and current row
[5:20] lag gives you the previous row, so you get the change since yesterday in one line
[7:45] last value surprises everybody, it returns the current row, because the frame stops there
