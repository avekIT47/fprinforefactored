import React from 'react';
import { Link } from 'react-router-dom';
import { Breadcrumbs } from '@/shared/ui/Breadcrumbs/Breadcrumbs';
import { Card } from '@/shared/ui/Card/Card';
import { usePageMeta } from '@/shared/lib/seo';

export const AboutPage: React.FC = () => {
  usePageMeta({
    title: 'О федерации — ФПР',
    description:
      'Федерация пауэрлифтинга России: общероссийская спортивная федерация, развивающая пауэрлифтинг в субъектах РФ.',
    canonicalPath: '/about',
  });

  return (
    <div className="container">
      <Breadcrumbs items={[{ label: 'О федерации' }]} />
      <h1>О федерации</h1>
      <Card>
        <p>
          Федерация пауэрлифтинга России (ФПР) — общероссийская спортивная организация,
          объединяющая региональные отделения в субъектах Российской Федерации и развивающая
          пауэрлифтинг: троеборье, жим, становую тягу.
        </p>
        <p>
          На этом сайте собрана информация о региональных отделениях федерации:{' '}
          <Link to="/regions">контакты и сайты регионов</Link>,{' '}
          <Link to="/calendar">календарь соревнований</Link>,{' '}
          <Link to="/protocols">протоколы</Link> и <Link to="/documents">официальные документы</Link>.
        </p>
        <p>
          Данные по регионам собираются из официальных источников и проверяются модераторами.
          Если вы нашли неточность — воспользуйтесь кнопкой «Сообщить об ошибке» на странице
          региона или напишите через <Link to="/contacts">страницу контактов</Link>.
        </p>
      </Card>
    </div>
  );
};

export default AboutPage;
