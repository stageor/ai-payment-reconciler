-- old tables are removed, so program can be started many times
drop table if exists results;
drop table if exists payments;
drop table if exists orders;

create table orders (
    order_number integer primary key,
    customer text not null,
    item text not null,
    quantity integer not null,
    -- numeric keeps money exact, 2 means two digits after point
    amount numeric(10, 2) not null,
    order_date date not null
);

create table payments (
    payment_number text primary key,
    payer text not null,
    amount numeric(10, 2) not null,
    note text not null,
    paid_date date not null
);

-- one row for each payment, two rows if it pays two orders
create table results (
    payment_number text not null references payments,
    -- empty if payment has no order here
    order_number integer references orders,
    problem text not null,
    found_by text not null,
    -- only for not sure: says why person must look at it
    why text,
    -- database itself refuses same answer two times, even if program has mistake
    unique nulls not distinct (payment_number, order_number)
);
