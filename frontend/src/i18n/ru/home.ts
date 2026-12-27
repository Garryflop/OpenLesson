// Keep keys in sync with ../en/home.ts
export default {
  greeting: (name: string) => `Здравствуйте, ${name}!`,
  stats: {
    violations: "Материалы не сданы в срок",
    violationsHint: "Решите: продлить срок или отменить занятие",
    missing: "Скоро срок сдачи материалов",
    missingHint: "Осталось меньше 4 дней, документы не загружены",
    awaiting: "Не внесён явочный лист",
    awaitingHint: "Занятие прошло. Внесите посетителей, и они получат форму отзыва",
    ok: "Всё в порядке",
  },
  myLesson: {
    materials: (done: number, total: number) => `Материалы: ${done} из ${total}`,
    emptyTitle: "Нет запланированных занятий",
    emptyText: "Ваше открытое занятие появится после утверждения графика.",
  },
  feedback: {
    title: "Нужно заполнить Feedback",
    subtitle: "Отзывы о посещённых открытых занятиях",
    due: (date: string) => `до ${date}`,
    emptyTitle: "Всё заполнено",
    emptyText: "Новые формы появятся после посещения открытых занятий коллег.",
  },
  attention: {
    title: "Требует внимания",
    confirmAttendees: "Внесите явочный лист",
    deadline: (rel: string) => `Срок ${rel}`,
  },
  upcoming: {
    title: "Ближайшие открытые занятия",
    subtitle: "Следующие 14 дней — приходите, чтобы обменяться опытом",
    empty: "В ближайшие две недели занятий нет",
  },
  analyticsText: "Статистика по триместрам, кафедрам и преподавателям",
};
