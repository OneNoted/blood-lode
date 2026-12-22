from pathlib import Path
import subprocess

from fixture import Fixture


INITIAL = '''namespace cloudbank

fn sum(days: Vec<u64>) -> u64 {
    let total = 0u64
    for rain in days { total += rain }
    total
}
'''

UNITS = '''namespace cloudbank

fn millimeters(tenths: u64) -> str {
    "${tenths/10}.${tenths%10} mm"
}
'''

CHART = r'''namespace cloudbank

fn bar(value: u64, high: u64) -> str {
    if high == 0 { return "" }
    let cells = value*24/high
    std.text.repeat("▰",cells)
}

fn chart(days: Vec<u64>) -> str {
    let high = peak(days)
    let plot: Vec<u8> = []
    for i in 0..days.len() {
        let amount = millimeters(days[i])
        let marks = bar(days[i],high)
        plot.push_str("Day ${i+1}  $marks  $amount\n")
    }
    std.text.from_utf8_slice(plot.view_of()) ?? ""
}
'''

CHECKS = '''namespace cloudbank

test "a day without readings contributes no water" {
    assert sum([]) == 0
}

test "three rain showers add up" {
    assert sum([20,1,13]) == 34
}
'''

PEAK = '''
fn peak(days: Vec<u64>) -> u64 {
    let maximum = 0u64
    for value in days {
        if value > maximum { maximum = value }
    }
    maximum
}
'''

STREAKS = '''namespace cloudbank

fn dry_run(days: Vec<u64>) -> u64 {
    let current = 0u64
    let best = 0u64
    for value in days {
        if value == 0 {
            current += 1
            if current > best { best = current }
        } else {
            current = 0
        }
    }
    best
}
'''

DAYS = "[0,2,27,84,0,0,11]"


def program(body,chart=""):
    return f'''namespace cloudbank

fn report(days: Vec<u64>) -> str {{
    "{body}"
}}

pub fn main() -> u8 {{
    provide {{ std.sys.SystemStdio }} {{
        let days: Vec<u64> = {DAYS}
        try {{
            std.sys.Stdio.println(report(days))?
{chart}            0u8
        }} catch {{
            std.sys.IoError {{ .. }} => 2u8,
        }}
    }}
}}
'''


class Journal:
    def __init__(self,repo):
        self.repo=repo
        self.files={}
        self.tip=""
        self.stage={}
        self.blobs={}

    def commit(self,message,other=""):
        rows=[]
        for path in sorted(self.stage.keys()-self.files.keys()):
            rows.append(f"0 {'0'*40}\t{path}\n")
        for path,text in sorted(self.files.items()):
            if self.stage.get(path)==text:
                continue
            if text not in self.blobs:
                self.blobs[text]=self.repo.blob(text.encode())
            rows.append(f"100644 {self.blobs[text]}\t{path}\n")
        self.repo.git("update-index","--index-info",data="".join(rows).encode())
        self.stage=self.files.copy()
        tree=self.repo.oid("write-tree")
        parents=[id for id in (self.tip,other) if id]
        self.tip=self.repo.commit(message,tree,*parents)
        self.repo.git("update-ref","refs/heads/main",self.tip)

    def release(self,minor,title,notes):
        version=f"0.{minor}.0"
        self.files["package.blood"]=f'''Package {{
    name: "cloudbank"
    version: "{version}"
    src: "src"
    entry: "cloudbank.main"
}}
'''
        self.files[f"docs/releases/v{version}.md"]=f"# {title}\n\n{notes.strip()}\n"
        self.commit(title)
        self.repo.git("tag","-a",f"v{version}",self.tip,"-m",title)


def journal(repo):
    book=Journal(repo)
    files=book.files
    files["src/totals.blood"]=INITIAL
    files["src/main.blood"]=program("Total ${sum(days)}")
    book.commit("Add seven daily readings from the north ridge")
    files["src/station_tests.blood"]=CHECKS
    book.commit("Cover empty weeks and isolated showers")
    book.release(1,"Publish the first rain journal","The ridge station records one reading per day in tenths of a millimeter. The first report adds up all seven days.")

    files["src/units.blood"]=UNITS
    book.commit("Keep the last digit when converting to millimeters")
    files["src/main.blood"]=program("Total ${millimeters(sum(days))}")
    files["src/station_tests.blood"]+='''
test "decimal labels preserve zero tenths" {
    assert millimeters(20) == "2.0 mm"
}
'''
    book.commit("Print station totals with units")
    book.release(2,"Show rainfall in millimeters","Readings now share a single unit label. A whole millimeter keeps a trailing zero so that the printed precision stays visible.")

    files["src/statistics.blood"]=files.pop("src/totals.blood")
    book.commit("Move totals into the statistics module")
    files["src/statistics.blood"]+=PEAK
    files["src/main.blood"]=program("Total ${millimeters(sum(days))} · Peak ${millimeters(peak(days))}")
    book.commit("Find the wettest day without sorting the week")
    book.release(3,"Report the weekly peak","The Peak field identifies the largest single reading. The station preserves input order for plotting.")

    split=book.tip
    saved=files.copy()
    files["src/chart.blood"]=CHART
    book.commit("Scale daily bars to the maximum reading")
    chart=book.tip
    repo.git("update-ref","refs/heads/daily-chart",chart)
    book.tip=split
    files.clear()
    files.update(saved)
    files["README.md"]="# Cloudbank\n\nA weekly rain journal for the north ridge.\n"
    book.commit("Describe the station and its weekly cadence")
    files["src/chart.blood"]=CHART
    stage="            std.sys.Stdio.println(chart(days))?\n"
    label="Total ${millimeters(sum(days))} · Peak ${millimeters(peak(days))}"
    files["src/main.blood"]=program(label,stage)
    book.commit("Merge the daily chart into the station report",chart)
    book.release(4,"Plot daily readings on one scale","Each day gets a bar. The wettest day fills 24 cells. Empty weeks avoid division by zero.")

    files["src/streaks.blood"]=STREAKS
    book.commit("Count consecutive days without rainfall")
    files["src/station_tests.blood"]+='''
test "a dry run can end on the final day" {
    assert dry_run([0,5,0,0,0]) == 3
}
'''
    label+=" · Dry run ${dry_run(days)}"
    files["src/main.blood"]=program(label,stage)
    book.commit("Include dry spells that cross the end of the week")
    book.release(5,"Find the longest dry spell","Cloudbank now reports the longest run of zero readings. A spell can run right up to the last day in a report.")

    files["src/statistics.blood"]+='''
fn mean(days: Vec<u64>) -> u64 {
    if days.len() == 0 { return 0 }
    (sum(days)+days.len()/2)/days.len()
}
'''
    book.commit("Round the daily mean to the nearest tenth")
    label+=" · Mean ${millimeters(mean(days))}"
    files["src/main.blood"]=program(label,stage)
    book.commit("Add the daily mean to the summary line")
    book.release(6,"Compare weekly totals and daily means","Read the daily mean alongside the weekly total. The calculation includes dry days and rounds only at the end.")

    files["src/chart.blood"]=CHART.replace("value*24/high","(value*24+high/2)/high")
    book.commit("Round chart widths to the closest cell")
    files["src/station_tests.blood"]+='''
test "an empty week has a defined scale" {
    assert mean([]) == 0
    assert bar(0,0) == ""
}
'''
    book.commit("Keep dry weeks printable")
    book.release(7,"Round chart widths consistently","Bars use the same rounding convention as the weekly summary. Exact measurements remain on the right of each row.")

    files["src/chart.blood"]=files["src/chart.blood"].replace("fn bar(value: u64, high: u64)", "fn bar(value: u64, high: u64, width: u64)").replace("if high == 0", "if high == 0 || value == 0 || width == 0").replace("value*24","value*width").replace('    std.text.repeat("▰",cells)','    if cells == 0 { return "·" }\n    std.text.repeat("▰",cells)').replace("bar(days[i],high)","bar(days[i],high,24)")
    files["src/station_tests.blood"]=files["src/station_tests.blood"].replace("bar(0,0)","bar(0,0,24)")
    book.commit("Mark readings smaller than half a chart cell")
    files["src/station_tests.blood"]+='''
test "a trace remains distinct from a dry day" {
    assert bar(1,100,24) == "·"
    assert bar(0,100,24) == ""
    assert bar(100,100,4) == "▰▰▰▰"
}
'''
    book.commit("Exercise zero, trace and full-width readings")
    files["src/main.blood"]=files["src/main.blood"].replace("[0,2,27","[0,1,27")
    files["README.md"]+="\nA centered dot marks rain below half a chart cell. A blank bar means the gauge stayed dry.\n"
    book.commit("Use a light shower in the example week")
    book.release(8,"Keep light rain visible on narrow charts","""
A day with just 0.1 mm of rain used to disappear next to a storm. A centered dot now marks any positive reading too small to fill half a cell.

## Read the chart

- A blank bar means no measurable rain.
- A dot marks a trace below the chart scale.
- The number beside each bar preserves the full reading.

## Compare two mornings

~~~text
Day 1    0.0 mm
Day 2  ·  0.1 mm
~~~

## Choose a width

The bar function accepts a width in cells. The weekly display uses 24. A width of zero suppresses all marks while keeping the numeric labels.
""")


if __name__=="__main__":
    path=Path("build/cloudbank")
    path.parent.mkdir(exist_ok=True)
    if path.exists():
        raise SystemExit("Reuse build/cloudbank or move it first.")
    repo=Fixture(path,bare=True)
    journal(repo)
    with Path("build/cloudbank.html").open("wb") as stream:
        subprocess.run(["transfusion","run","--","explore",path,"HEAD","8","Cloudbank"],stdout=stream,check=True)
    print("Open build/cloudbank.html")
