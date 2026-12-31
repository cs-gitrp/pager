"""Two releases with a real bug each. python releases.py payment|quote < original > patched"""
import sys
from patch import once

PAYMENT = """      throw new Error('Credit card info is invalid.');
    }
"""
PAYMENT_NEW = PAYMENT + """
    // Send each card to its bank by the first digits.
    if (cardType === 'visa' && !/^4(4|53|76)/.test(number)) {
      throw new Error(`No bank found for the card ending ${lastFourDigits}.`);
    }
"""
QUOTE = "        $quote = round($costPerItem * $numberOfItems, 2);\n"
QUOTE_NEW = """        $surcharge = 0.0;
        for ($i = 0; $i < $numberOfItems; $i++) {
            $surcharge += regionalSurcharge($i);
        }
        $quote = round($costPerItem * $numberOfItems + $surcharge, 2);
"""
QUOTE_FN = """function regionalSurcharge(int $item): float
{
    usleep(%d); // the rates service answers one item at a time
    return 0.0;
}

function calculateQuote("""


def release(which, text, slow_us=40000):
    if which == "payment":
        return once(text, PAYMENT, PAYMENT_NEW)
    return once(once(text, QUOTE, QUOTE_NEW), "function calculateQuote(", QUOTE_FN % slow_us)


if __name__ == "__main__":
    sys.stdout.write(release(sys.argv[1], sys.stdin.read(), *map(int, sys.argv[2:])))
