package time

import "syscall"

// Added while building kubectl and kube-apiserver for playing back a recording; their own source stays as it is (see build.sh).
// With PAGER_NOW (seconds since 1970) the clock on the wall stands still at that second: "5m ago" then means what it meant when the recording ended.
// The other clock, the one that measures how long something takes, runs on, so timeouts still work.
var pagerNow, pagerStands = readPagerNow()

func readPagerNow() (n int64, ok bool) {
	s, found := syscall.Getenv("PAGER_NOW")
	if !found || s == "" {
		return 0, false
	}
	for i := 0; i < len(s); i++ {
		if s[i] < '0' || s[i] > '9' {
			return 0, false
		}
		n = n*10 + int64(s[i]-'0')
	}
	return n, true
}

// Now returns the current local time.
func Now() Time {
	t := realNow()
	if pagerStands {
		t.wall &^= nsecMask
		t.addSec(pagerNow - t.unixSec())
	}
	return t
}
