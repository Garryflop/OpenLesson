import { useMutation, useQueryClient } from "@tanstack/react-query";
import clsx from "clsx";
import { Check, CheckCircle2, ClipboardCheck, Hourglass, Save, Send, Sparkles, Undo2 } from "lucide-react";
import { useState } from "react";
import { api } from "../api/client";
import type { Analysis, Conclusion, Feedback, FeedbackSummaryResult, LessonFeedback, ReviewState } from "../api/types";
import { useI18n } from "../i18n";
import { fmtDateTime } from "../lib/format";
import { Badge, Button, EmptyState, Field, Modal, Textarea, useConfirm, useToast } from "./ui";

/** Reloads everything that depends on a step of the review path: the lesson, the lists and the tiles of the home page. */
export function useReviewRefresh(lessonId: number) {
  const qc = useQueryClient();
  return () =>
    Promise.all(
      [["lesson-feedback", lessonId], ["lesson", lessonId], ["lessons"], ["feedback"], ["feedback-control"], ["acknowledgements"]].map((queryKey) =>
        qc.invalidateQueries({ queryKey }),
      ),
    );
}

const STATE_TONES = { collecting: "sky", to_check: "amber", sent: "blue", acknowledged: "green" } as const;

export function ReviewStateBadge({ state }: { state: ReviewState | null }) {
  const t = useI18n().t.lesson.review;
  return state && <Badge tone={STATE_TONES[state]}>{t.states[state]}</Badge>;
}

/** The decision of the methodist about one review. The text of the review is never edited. */
export function ReviewCheck({ review, lessonId }: { review: Feedback; lessonId: number }) {
  const { t: tt } = useI18n();
  const t = tt.lesson.review;
  const toast = useToast();
  const refresh = useReviewRefresh(lessonId);
  const [returning, setReturning] = useState(false);
  const [note, setNote] = useState("");
  const check = useMutation({
    mutationFn: (body: { decision: "accept" | "return"; note?: string }) => api.post(`/api/feedback/${review.id}/check`, body),
    onSuccess: (_, { decision }) => {
      if (decision === "return") {
        setReturning(false);
        setNote("");
        toast(t.returnedToast);
      }
      return refresh();
    },
    onError: (e: Error) => toast(e.message, "error"),
  });
  return (
    <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-gray-100 pt-3">
      {review.check_status === "accepted" ? (
        <Badge tone="green">
          <Check className="size-3.5" aria-hidden /> {t.accepted}
        </Badge>
      ) : (
        <Button
          size="sm"
          variant="secondary"
          icon={<Check className="size-3.5" />}
          loading={check.isPending && !returning}
          onClick={() => check.mutate({ decision: "accept" })}
        >
          {t.accept}
        </Button>
      )}
      <Button size="sm" variant="ghost" icon={<Undo2 className="size-3.5" />} onClick={() => setReturning(true)}>
        {t.returnToAuthor}
      </Button>
      <Modal
        open={returning}
        onClose={() => setReturning(false)}
        title={t.returnTitle}
        persistent
        footer={
          <>
            <Button variant="ghost" onClick={() => setReturning(false)}>
              {tt.common.actions.cancel}
            </Button>
            <Button disabled={note.trim().length < 3} loading={check.isPending} onClick={() => check.mutate({ decision: "return", note })}>
              {t.returnConfirm}
            </Button>
          </>
        }
      >
        <div className="space-y-4">
          <p className="text-sm leading-relaxed text-gray-600">{t.returnText(review.author?.full_name ?? "")}</p>
          <Field label={t.returnNote}>
            <Textarea rows={3} value={note} maxLength={1000} onChange={(e) => setNote(e.target.value)} placeholder={t.returnPlaceholder} />
          </Field>
        </div>
      </Modal>
    </div>
  );
}

type Draft = { strengths: string; recommendations: string; summary: string };

const toDraft = (c: Conclusion | null): Draft => ({
  strengths: c?.strengths ?? "",
  recommendations: c?.recommendations ?? "",
  summary: c?.summary ?? "",
});

const fromAi = ({ provider, result: r }: Analysis<FeedbackSummaryResult>): Draft => ({
  strengths: r.strengths.join("\n"),
  recommendations: [...new Set([...r.improvements, ...r.recommendations])].join("\n"),
  // without a language model the summary only tells how it was made, so the last word stays with the methodist
  summary: provider === "local" ? "" : r.summary,
});

/** The methodist writes the conclusion here and sends it to the teacher together with the reviews. */
export function ConclusionEditor({ data, lessonId }: { data: LessonFeedback; lessonId: number }) {
  const { t: tt } = useI18n();
  const t = tt.lesson.review;
  const toast = useToast();
  const confirm = useConfirm();
  const refresh = useReviewRefresh(lessonId);
  // null: nothing is typed yet, the fields show the saved text
  const [draft, setDraft] = useState<Draft | null>(null);
  const saved = toDraft(data.conclusion);
  const value = draft ?? saved;
  const dirty = JSON.stringify(value) !== JSON.stringify(saved);
  const set = (key: keyof Draft, text: string) => setDraft({ ...value, [key]: text });
  const url = `/api/lessons/${lessonId}/conclusion`;
  const onError = (e: Error) => toast(e.message, "error");

  const save = useMutation({
    mutationFn: () => api.put(url, value),
    onSuccess: async () => {
      await refresh();
      setDraft(null);
      toast(t.savedToast);
    },
    onError,
  });
  const send = useMutation({
    mutationFn: async () => {
      if (dirty) await api.put(url, value);
      await api.post(`${url}/send`);
    },
    onSuccess: async () => {
      await refresh();
      toast(t.sentToast);
    },
    onError,
  });
  const ai = useMutation({
    mutationFn: async () => data.ai_summary ?? (await api.post<Analysis<FeedbackSummaryResult>>(`/api/lessons/${lessonId}/ai/feedback`)),
    onSuccess: (analysis) => {
      setDraft(fromAi(analysis));
      if (!data.ai_summary) void refresh();
    },
    onError,
  });

  const takeDraft = async () => {
    const empty = !value.strengths.trim() && !value.recommendations.trim() && !value.summary.trim();
    if (empty || (await confirm({ title: t.aiReplaceTitle, text: t.aiReplaceText, confirmLabel: t.aiReplaceConfirm }))) ai.mutate();
  };
  const onSend = async () => {
    if (await confirm({ title: t.sendTitle, text: t.sendText(data.stats.submitted), confirmLabel: t.send })) send.mutate();
  };

  // the server knows only the saved text, the last word about the empty conclusion is here
  const blockers = data.blockers.filter((b) => b.code !== "summary").map((b) => b.text);
  if (!value.summary.trim()) blockers.push(t.summaryRequired);

  return (
    <section className="rounded-2xl border border-brand-100 bg-brand-50/40 p-4" aria-labelledby="conclusion-title">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 id="conclusion-title" className="flex items-center gap-2 font-semibold text-gray-900">
          <ClipboardCheck className="size-4 text-brand-600" aria-hidden /> {t.conclusion}
        </h3>
        {data.stats.submitted > 0 && (
          <Button size="sm" variant="secondary" icon={<Sparkles className="size-3.5" />} loading={ai.isPending} onClick={() => void takeDraft()}>
            {t.aiDraft}
          </Button>
        )}
      </div>
      <p className="mt-1 text-sm text-gray-500">{t.conclusionHint}</p>
      <div className="mt-4 space-y-4">
        <Field label={t.strengths}>
          <Textarea rows={3} maxLength={8000} value={value.strengths} onChange={(e) => set("strengths", e.target.value)} />
        </Field>
        <Field label={t.recommendations}>
          <Textarea rows={3} maxLength={8000} value={value.recommendations} onChange={(e) => set("recommendations", e.target.value)} />
        </Field>
        <Field label={t.summary} required>
          <Textarea rows={3} maxLength={8000} value={value.summary} onChange={(e) => set("summary", e.target.value)} />
        </Field>
      </div>
      <div className="mt-4 flex flex-wrap items-center gap-2">
        <Button icon={<Send className="size-4" />} disabled={blockers.length > 0} loading={send.isPending} onClick={() => void onSend()}>
          {t.send}
        </Button>
        <Button variant="secondary" icon={<Save className="size-4" />} disabled={!dirty} loading={save.isPending} onClick={() => save.mutate()}>
          {tt.common.actions.save}
        </Button>
        {dirty && <span className="text-sm text-gray-500">{t.unsaved}</span>}
      </div>
      {blockers.length > 0 && (
        <div className="mt-3 text-sm text-amber-800" role="status">
          {t.cannotSend}
          <ul className="mt-1 list-disc space-y-0.5 pl-5">
            {blockers.map((text) => (
              <li key={text}>{text}</li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}

/** What the teacher sees while the reviews are being collected and checked. */
export function ReviewsPending({ state }: { state: ReviewState | null }) {
  const t = useI18n().t.lesson.review;
  return <EmptyState icon={<Hourglass />} title={state === "collecting" ? t.collectingTitle : t.checkingTitle} text={t.pendingText} />;
}

/** «Read 2 of 4»: how many reviews, and the conclusion, the teacher has marked as read. */
export function AckProgress({ items, conclusion, own }: { items: Feedback[]; conclusion: Conclusion; own: boolean }) {
  const t = useI18n().t.lesson.review;
  const marks = [...items, conclusion].map((x) => x.acknowledged_at);
  const done = marks.filter(Boolean).length;
  const all = done === marks.length;
  return (
    <div role="status" className={clsx("rounded-xl px-4 py-3", all ? "bg-emerald-50 text-emerald-800" : "bg-brand-50 text-brand-900")}>
      <div className="flex items-center gap-2 text-sm font-medium">
        {all && <CheckCircle2 className="size-4 shrink-0" aria-hidden />}
        {t.ackProgress(done, marks.length)}
      </div>
      <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-white">
        <div className={clsx("h-full rounded-full transition-[width]", all ? "bg-emerald-500" : "bg-brand-500")} style={{ width: `${(done / marks.length) * 100}%` }} />
      </div>
      {own && !all && <p className="mt-2 text-[13px]">{t.ackHint}</p>}
    </div>
  );
}

/** The mark of the teacher keeps its first date and cannot be removed: it is the proof for the methodists. */
export function AckMark({ at, url, lessonId, own }: { at: string | null; url: string; lessonId: number; own: boolean }) {
  const t = useI18n().t.lesson.review;
  const toast = useToast();
  const refresh = useReviewRefresh(lessonId);
  const mark = useMutation({
    mutationFn: () => api.post(url),
    onSuccess: refresh,
    onError: (e: Error) => toast(e.message, "error"),
  });
  return (
    <div className="mt-3 border-t border-gray-200/70 pt-3 text-sm">
      {at ? (
        <span className="inline-flex items-center gap-1.5 text-emerald-700">
          <CheckCircle2 className="size-4 shrink-0" aria-hidden /> {t.ackAt(fmtDateTime(at))}
        </span>
      ) : own ? (
        <Button variant="secondary" className="w-full sm:w-auto" icon={<Check className="size-4" />} loading={mark.isPending} onClick={() => mark.mutate()}>
          {t.acknowledge}
        </Button>
      ) : (
        <span className="text-gray-500">{t.notAcknowledged}</span>
      )}
    </div>
  );
}

/** The conclusion as the teacher and the staff read it. */
export function ConclusionCard({ conclusion, lessonId, own }: { conclusion: Conclusion; lessonId: number; own: boolean }) {
  const t = useI18n().t.lesson.review;
  const parts: [string, string | null][] = [
    [t.strengths, conclusion.strengths],
    [t.recommendations, conclusion.recommendations],
    [t.summary, conclusion.summary],
  ];
  return (
    <section className="rounded-2xl border border-brand-100 bg-brand-50/40 p-4" aria-labelledby="conclusion-title">
      <h3 id="conclusion-title" className="flex items-center gap-2 font-semibold text-gray-900">
        <ClipboardCheck className="size-4 text-brand-600" aria-hidden /> {t.conclusion}
      </h3>
      <p className="mt-0.5 text-xs text-gray-500">
        {conclusion.author?.full_name}
        {conclusion.sent_at && ` · ${t.sentAt(fmtDateTime(conclusion.sent_at))}`}
      </p>
      <dl className="mt-3 space-y-3 text-sm">
        {parts.map(
          ([title, text]) =>
            text && (
              <div key={title}>
                <dt className="text-[13px] text-gray-500">{title}</dt>
                <dd className="whitespace-pre-line text-gray-800">{text}</dd>
              </div>
            ),
        )}
      </dl>
      <AckMark at={conclusion.acknowledged_at} url={`/api/lessons/${lessonId}/conclusion/acknowledge`} lessonId={lessonId} own={own} />
    </section>
  );
}
