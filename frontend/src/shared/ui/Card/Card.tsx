import React from 'react';
import styles from './Card.module.css';

interface CardProps extends React.HTMLAttributes<HTMLDivElement> {
  padded?: boolean;
}

export const Card: React.FC<CardProps> = ({ padded = true, className, children, ...rest }) => (
  <div
    className={[styles.card, padded ? styles.padded : '', className].filter(Boolean).join(' ')}
    {...rest}
  >
    {children}
  </div>
);

export default Card;
