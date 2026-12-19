"""Original practice briefs. Position defines the stable external ID."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Project:
    title: str
    track: str
    level: str
    tags: tuple
    goal: str
    test: str


LEVELS = ["Starter", "Intermediate", "Advanced"]
RAW = """
#Python
Expense splitter|money files|Split a shared dinner bill in integer paise and print a settlement list.|Three people share INR 100. Verify that all shares sum exactly to the bill.
Download organizer|files automation|Group downloads by extension and preview proposed moves before applying them.|Place two equal filenames in different folders. Neither may be overwritten.
Exam countdown|dates planning|Read exam dates from CSV and print the next three subjects in order.|An exam today must appear before a later one, even across a month boundary.
Receipt parser|money text|Extract line totals and taxes from a plain-text receipt and flag discrepancies.|A refund must reduce the total without losing the original line.
Habit journal|dates storage|Build a journal that resumes a daily history after restart.|Enter two updates on one day. The streak must count that day once.
Offline sync planner|files recovery|Compare two folder manifests and produce a reversible synchronization plan.|Edit the same file on both sides and show a conflict without touching either file.
#Algorithms
Campus directions|graphs search|Find a shortest walking route between campus buildings using a queue.|A disconnected destination must produce a clear no-route result.
Seat allocator|queues planning|Give cancelled seats to students in waitlist order.|A repeated registration must not move the student forward.
Revision intervals|sorting dates|Merge overlapping study windows to compute free time.|Nested windows must not double-count occupied minutes.
Search suggestions|search text|Build a prefix search over a local course catalog.|Mixed case and repeated titles must give deterministic results.
Cache simulator|memory queues|Compare least-recently-used and first-in-first-out eviction on the same trace.|Confirm that hitting a cached key refreshes only the intended policy.
Course dependencies|graphs planning|Schedule eligible courses using prerequisite edges and detect cycles.|A circular prerequisite must yield a readable explanation of the blocked courses.
#Databases
Hostel inventory|storage SQL|Create an SQLite register of borrowed lab equipment.|Reject a second loan for a device that is already out.
Marks register|SQL reporting|Join students and exam results, including those missing a grade.|An absent student must not be counted as scoring zero.
Spending ledger|SQL money|Compute monthly spending totals using grouped queries.|Compare refunds and duplicate invoices against a hand-computed total.
Room reservations|SQL dates|Prevent overlapping bookings with one database transaction.|Two people trying to reserve the same period cannot both succeed.
Index explorer|SQL performance|Compare query plans and elapsed times before and after indexing.|Verify identical rows for both plans, even for an empty result.
Snapshot recovery|storage recovery|Build a restore tool that verifies a saved database before replacing local state.|Try a truncated file and confirm the original database remains readable.
#Backend
Quote service|API text|Serve searchable notes through a local FastAPI route.|A missing note ID must produce an explicit error.
Unit converter|API validation|Convert measurements through a typed local API.|Reject an unknown unit and a non-finite input.
Task inbox|API storage|Persist tasks and expose paginated results.|Reload two adjacent pages and check there are no duplicate IDs.
Import worker|queues files|Process local CSV uploads in a background job with progress reporting.|Cancel halfway and confirm no partial rows become visible.
Request journal|API reporting|Measure response time and summarize errors across local requests.|An empty journal must report no observations instead of invented latency.
Retry-safe orders|API SQL|Make a local order endpoint safe to retry using an idempotency key.|Repeat one request five times and verify that exactly one order exists.
#Data analysis
Mess demand|tables dates|Summarize weekly meal counts with pandas and chart the peak day.|Leave one day unreported and keep it distinct from zero attendance.
Attendance gaps|tables validation|Identify missing attendance records and inconsistent student IDs.|Two conflicting entries must appear in a separate review table.
Price basket|money charts|Compare the cost of a fixed grocery basket across two months.|If a price is missing, flag the incomplete basket before comparing totals.
Commute explorer|charts dates|Visualize median commute time by hour using local observations.|One extreme delay should affect the mean more than the median.
Survey audit|tables reporting|Report counts by category and quantify unanswered questions.|Verify that each question uses its own response denominator.
Cohort retention|SQL tables|Measure repeat usage for monthly signup cohorts.|Never count future months as confirmed inactivity.
#Machine learning
Baseline bench|metrics tables|Compare a majority classifier against a logistic model on a teaching dataset.|Manually check the confusion matrix on a tiny holdout.
Feature audit|validation metrics|Find missing, constant and duplicated input columns before training.|Check that the target column is excluded from transformation.
Regression clinic|metrics charts|Plot prediction residuals for a simple numeric forecast.|Confirm that positive and negative errors do not cancel in mean absolute error.
Customer segments|vectors tables|Group fictional purchasing profiles with k-means and inspect cluster centers.|Scale the columns and compare assignments before and after scaling.
Leakage detective|validation dates|Compare a time-ordered evaluation with a deliberately invalid future feature.|Changing future information must leave the honest training matrix unchanged.
Review prioritizer|metrics queues|Rank simulated cases under a fixed daily capacity.|Tie two scores and prove that your ordering never exceeds the daily limit.
#Deep learning
Tensor shapes|tensors validation|Build a shape inspector for batches of small grayscale images.|Reject a batch with an unexpected channel count.
Gradient notebook|tensors metrics|Compare an automatic derivative against a finite-difference estimate.|Use a smooth test function and show how step size changes the error.
Activation viewer|charts tensors|Plot several activation functions and their gradients using PyTorch.|Verify the gradient of a linear function stays constant.
Learning curve|metrics tensors|Train a small feedforward network and chart training and validation loss.|Show that validation examples never enter the optimizer step.
Image classifier|images tensors|Train a compact CNN on a locally available labeled image set.|Check that train and test folders do not share identical images.
Embedding search|vectors search|Encode items into a learned vector space and retrieve nearest neighbours.|Remove the query item from its own result list.
#Systems
Log counter|files reporting|Summarize events from a local application log by severity.|Skip an invalid line and report the number skipped.
Process timeline|queues charts|Simulate first-come-first-served scheduling with arrival times.|An idle gap must not increase the waiting time of a later job.
Memory blocks|memory planning|Simulate allocating and freeing fixed blocks.|Reject a double free without changing the free count.
Page replacement|memory performance|Compare page faults for multiple replacement algorithms.|A repeated page already in memory must count as a hit.
Job controller|automation queues|Run a cancellable CPU task without freezing a desktop window.|Cancel and relaunch repeatedly without callbacks from the previous job.
Resource graph|graphs recovery|Draw a simulated resource allocation graph and identify circular waits.|An acyclic trace must produce no circular wait warning.
#Networks
Packet ledger|reporting tables|Count bytes in a synthetic packet metadata file by protocol.|Ignore invalid lengths and report their row numbers.
Address sorter|sorting validation|Sort a list of fictional IP addresses numerically.|Verify numeric ordering for addresses ending in 2 and 10.
Latency chart|charts performance|Plot latency and jitter from simulated request timings.|Keep timeouts separate from zero-millisecond responses.
Routing simulator|graphs performance|Compute least-cost paths over a fictional weighted network.|Disable one edge and check that the selected route changes if needed.
Delivery simulator|queues recovery|Model reliable delivery in a local simulation with dropped messages.|A duplicate delivery must not duplicate application output.
Bandwidth planner|planning performance|Compare transfer times for competing streams on a simulated link.|Check that allocated rates never exceed the link capacity.
#Language AI
Token counter|text reporting|Compare frequent words across two local study documents.|Normalize case while preserving the original documents.
Study search|search text|Implement keyword search with context snippets over plain-text notes.|An absent phrase should return an empty result with no fabricated snippet.
Document vectors|vectors text|Represent notes as term counts and rank related documents.|Handle an empty note without dividing by zero.
Chunk inspector|text validation|Split long notes into overlapping passages with source offsets.|Verify that each retrieved passage maps back to exact original characters.
Retrieval benchmark|search metrics|Measure whether a correct study passage appears among the first five results.|Compute the result manually for three queries.
Semantic bookshelf|vectors graphs|Connect related notes using local embeddings and explore the graph.|An isolated note must remain visible even without any neighbours.
"""
ITEMS = []
for line in RAW.strip().splitlines():
    if line.startswith("#"):
        track = line[1:]
        continue
    title, tags, goal, test = line.split("|")
    ITEMS.append(
        Project(
            title,
            track,
            LEVELS[[0, 0, 0, 1, 1, 2][len(ITEMS) % 6]],
            tuple(tags.split()),
            goal,
            test,
        )
    )
TRACKS = list(dict.fromkeys(x.track for x in ITEMS))


def code(i):
    return f"N{i+1:03}"
