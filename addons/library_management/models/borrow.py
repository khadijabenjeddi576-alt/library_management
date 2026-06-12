from odoo import models, fields, api
from odoo.exceptions import ValidationError

class LibraryBorrow(models.Model):
    _name = 'library.borrow'
    _description = 'Library Borrow'

    name = fields.Char(string="Reference", readonly=True, default="New")
    partner_id = fields.Many2one('res.partner', string="Client", required=True)
    book_id = fields.Many2one('product.product', string="Book", required=True)
    date_start = fields.Date(string="Date Emprunt", required=True)
    date_end = fields.Date(string="Date Retour", required=True)
    duration = fields.Integer(string="Durée (jours)", compute="_compute_duration", store=True)
    price_per_day = fields.Float(string="Prix/Jour", related='book_id.lst_price', readonly=True)
    amount_total = fields.Float(string="Montant Total", compute="_compute_amount", store=True)
    state = fields.Selection([
        ('draft', 'Brouillon'),
        ('borrowed', 'Emprunté'),
        ('returned', 'Retourné'),
    ], string="État", default='draft')
    invoice_id = fields.Many2one('account.move', string="Facture")

    @api.depends('date_start', 'date_end')
    def _compute_duration(self):
        for rec in self:
            if rec.date_start and rec.date_end:
                delta = rec.date_end - rec.date_start
                rec.duration = delta.days
            else:
                rec.duration = 0

    @api.depends('duration', 'price_per_day', 'date_end', 'state')
    def _compute_amount(self):
        for rec in self:
            if rec.duration and rec.price_per_day:
                today = fields.Date.today()
                base_amount = rec.price_per_day * rec.duration
                if rec.date_end and today > rec.date_end and rec.state == 'borrowed':
                    late_days = (today - rec.date_end).days
                    penalty = late_days * 5
                else:
                    penalty = 0
                rec.amount_total = base_amount + penalty
            else:
                rec.amount_total = 0

    def action_borrow(self):
        self.state = 'borrowed'

    def action_return(self):
        self.state = 'returned'
        self._create_invoice()

    def _create_invoice(self):
        invoice = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.partner_id.id,
            'invoice_line_ids': [(0, 0, {
                'product_id': self.book_id.id,
                'name': f"Emprunt: {self.book_id.name} ({self.duration} jours)",
                'quantity': self.duration,
                'price_unit': self.price_per_day,
            })]
        })
        self.invoice_id = invoice.id