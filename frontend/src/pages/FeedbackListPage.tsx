import { useQuery } from "@tanstack/react-query";
import { ArrowRight, ChevronRight, Inbox, MessageSquareText } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import { api } from "../api/client";
import type { Feedback, Lesson, ReceivedFeedback } from "../api/types";
import { useAuth, useSystem } from "../auth";
import { AckProgress, ReviewsPending } from "../components/review";
import { Stars } from "../components/sections";
import { Avatar, Badge, Card, EmptyState, ErrorBox, PageHeader, RowsSkeleton, SectionTitle, Segmented, StatusBadge, usePageTitle } from "../components/ui";
import { useI18n } from "../i18n";
import { fmtDate, fmtDateTime, relative } from "../lib/format";

type Item = Feedback & { lesson: Lesson };
type Tab = "received" | "written";

const STATUS_TONE = {
  pending: "amber" as const,
  draft: "blue" as const,
  submitted: "green" as const,
  expired: "red" as const,
};

const isOpen = (f: Feedback) => f.status === "pending" || f.status === "draft";

function Row({ f }: { f: Item }) {
  const fb = useI18n().t.feedback;
  const { now } = useSystem();
  const open = isOpen(f);
  return (
    <Link to={`/feedback/${f.id}`} className="flex items-center gap-4 px-5 py-4 transition hover:bg-gray-50">
      <div className="min-w-0 flex-1">
        <div className="truncate font-medium text-gray-900">{f.lesson.topic}</div>
        <div className="mt-0.5 truncate text-sm text-gray-500">
          {f.lesson.teacher.full_name} · {fmtDate(f.lesson.date)} · {f.lesson.discipline}
        </div>
        <div className="mt-1 text-xs text-gray-500">
          {open ? (
            <span className="text-amber-700">{fb.fillBy(fmtDateTime(f.due_at), relative(f.due_at, now))}</span>
          ) : f.submitted_at ? (
            fb.sentAt(fmtDateTime(f.submitted_at))
          ) : (
            fb.expiredAt(fmtDateTime(f.due_at))
          )}
          {f.replies.length > 0 && <span className="ml-2 text-brand-600">· {fb.hasReply}</span>}
        </div>
      </div>
      {f.status === "submitted" && <Stars value={f.average} />}
      {open && f.check_status === "returned" ? (
        <Badge tone="red">{fb.returned}</Badge>
      ) : (
        <Badge tone={STATUS_TONE[f.status]}>{fb.status[f.status]}</Badge>
      )}
      <ChevronRight className="size-4 text-gray-400" />
    </Link>
  );
}

/** Forms I fill in about colleagues' lessons: open ones first, then the history. */
function Written({ items }: { items: Item[] }) {
  const fb = useI18n().t.feedback;
  const open = items.filter(isOpen);
  const done = items.filter((f) => !isOpen(f));
  if (!items.length)
    return (
      <Card>
        <EmptyState icon={<MessageSquareText className="size-6" />} title={fb.emptyTitle} text={fb.emptyText} />
      </Card>
    );
  return (
    <div className="space-y-6">
      {open.length > 0 && (
        <section>
          <SectionTitle count={open.length}>{fb.awaiting}</SectionTitle>
          <Card className="divide-y divide-gray-100 overflow-hidden">
            {open.map((f) => (
              <Row key={f.id} f={f} />
            ))}
          </Card>
        </section>
      )}
      {done.length > 0 && (
        <section>
          <SectionTitle count={done.length}>{fb.history}</SectionTitle>
          <Card className="divide-y divide-gray-100 overflow-hidden">
            {done.map((f) => (
              <Row key={f.id} f={f} />
            ))}
          </Card>
        </section>
      )}
    </div>
  );
}

/** Colleagues' reviews of my lessons; replying and the PDF stay on the lesson page. */
function Received({ entries }: { entries: ReceivedFeedback[] }) {
  const { t } = useI18n();
  const fb = t.feedback;
  if (!entries.length)
    return (
      <Card>
        <EmptyState icon={<Inbox className="size-6" />} title={fb.receivedEmptyTitle} text={fb.receivedEmptyText} />
      </Card>
    );
  return (
    <div className="space-y-6">
      {entries.map(({ lesson, items, conclusion }) => {
        const pending = lesson.review_state === "collecting" || lesson.review_state === "to_check";
        return (
          <Card key={lesson.id} className="overflow-hidden">
            <div className="flex flex-wrap items-start justify-between gap-3 px-5 pt-5 pb-4">
              <div className="min-w-0 flex-1 basis-60">
                <Link to={`/lessons/${lesson.id}`} className="font-semibold leading-snug text-gray-900 hover:text-brand-700">
                  {lesson.topic}
                </Link>
                <div className="mt-0.5 text-sm text-gray-500">
                  {fmtDate(lesson.date, true)} · {lesson.discipline}
                </div>
              </div>
              <div className="flex flex-wrap items-center gap-3">
                {!pending && <Stars value={lesson.avg_score} />}
                <span className="text-sm text-gray-500">{fb.reviewsOf(lesson.feedback_submitted, lesson.feedback_total)}</span>
                <StatusBadge status={lesson.status} />
              </div>
            </div>
            {pending && (
              <div className="border-t border-gray-100">
                <ReviewsPending state={lesson.review_state} />
              </div>
            )}
            {conclusion && (
              <div className="px-5 pb-4">
                <AckProgress items={items} conclusion={conclusion} own />
              </div>
            )}
            {items.length > 0 && (
              <ul className="divide-y divide-gray-100 border-t border-gray-100">
                {items.map((f) => (
                  <li key={f.id} className="px-5 py-4">
                    <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                      <Avatar name={f.author?.full_name ?? "—"} size="sm" />
                      <span className="min-w-0 flex-1 truncate text-sm font-medium text-gray-900">{f.author?.full_name}</span>
                      <Stars value={f.average} />
                    </div>
                    <dl className="mt-2 space-y-1.5 text-sm leading-relaxed text-gray-700">
                      {f.strengths && (
                        <div>
                          <dt className="inline font-medium text-gray-900">{fb.strengths}: </dt>
                          <dd className="inline">{f.strengths}</dd>
                        </div>
                      )}
                      {f.improvements && (
                        <div>
                          <dt className="inline font-medium text-gray-900">{fb.improvements}: </dt>
                          <dd className="inline">{f.improvements}</dd>
                        </div>
                      )}
                    </dl>
                    <div className="mt-1.5 text-xs text-gray-500">
                      {f.submitted_at && fb.sentAt(fmtDateTime(f.submitted_at))}
                      {f.replies.length > 0 && <span className="ml-2 text-brand-600">· {fb.replied}</span>}
                    </div>
                  </li>
                ))}
              </ul>
            )}
            <Link
              to={`/lessons/${lesson.id}${pending ? "" : "#feedback"}`}
              className="flex items-center justify-end gap-1.5 border-t border-gray-100 px-5 py-3 text-sm font-medium text-brand-600 transition hover:bg-gray-50"
            >
              {pending ? fb.openLesson : conclusion ? fb.readAndReply : fb.replyAndPdf} <ArrowRight className="size-4" aria-hidden />
            </Link>
          </Card>
        );
      })}
    </div>
  );
}

export default function FeedbackListPage() {
  const { t } = useI18n();
  const fb = t.feedback;
  usePageTitle(t.common.nav.myFeedback);
  const { isTeacher } = useAuth();
  const [params, setParams] = useSearchParams();
  const written = useQuery({ queryKey: ["feedback", "my"], queryFn: () => api.get<Item[]>("/api/feedback/my") });
  // only those who give lessons can receive reviews: the others see just the forms they fill in
  const received = useQuery({
    queryKey: ["feedback", "received"],
    queryFn: () => api.get<ReceivedFeedback[]>("/api/feedback/received"),
    enabled: isTeacher,
  });
  const items = written.data ?? [];
  const entries = received.data ?? [];
  const openCount = items.filter(isOpen).length;

  // without ?tab: forms waiting to be filled in come first, then reviews of my lessons if there are any
  const asked = params.get("tab");
  const tab: Tab = !isTeacher
    ? "written"
    : asked === "received" || asked === "written"
      ? asked
      : openCount === 0 && entries.length > 0
        ? "received"
        : "written";
  const loading = written.isLoading || received.isLoading;
  const label = (full: string, short: string, count = 0) => (
    <>
      <span className="sm:hidden">{short}</span>
      <span className="hidden sm:inline">{full}</span>
      {count > 0 && <span className="tabular"> ({count})</span>}
    </>
  );

  return (
    <div>
      <PageHeader title={t.common.nav.myFeedback} subtitle={tab === "received" ? fb.receivedSubtitle : fb.listSubtitle} />
      {isTeacher && (
        <Segmented<Tab>
          className="mb-5"
          label={fb.tabs.label}
          value={tab}
          onChange={(v) => setParams({ tab: v }, { replace: true })}
          options={[
            { value: "received", label: label(fb.tabs.received, fb.tabs.receivedShort) },
            { value: "written", label: label(fb.tabs.written, fb.tabs.writtenShort, openCount) },
          ]}
        />
      )}
      <ErrorBox error={tab === "received" ? received.error : written.error} />
      {loading ? (
        <Card className="overflow-hidden">
          <RowsSkeleton rows={4} />
        </Card>
      ) : tab === "received" ? (
        <Received entries={entries} />
      ) : (
        <Written items={items} />
      )}
    </div>
  );
}
