-- old answers are removed, so rules can be started many times
delete from results;

insert into results (payment_number, order_number, problem, found_by)
select
    payment_number,
    order_number,
    -- first payment is fine, second one for same order is paid twice
    case when turn = 1 then 'none' else 'paid twice' end,
    'rule'
from (
    select
        payments.payment_number,
        orders.order_number,
        row_number() over (
            partition by orders.order_number
            order by payments.paid_date, payments.payment_number
        ) as turn
    from payments
    join orders
        -- all three must be same: number in note, amount and name
        on orders.order_number::text = substring(payments.note from '[0-9]{4}')
        and orders.amount = payments.amount
        and orders.customer = payments.payer
) as pairs;
