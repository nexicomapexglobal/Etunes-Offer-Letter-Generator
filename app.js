(() => {
  const form = document.getElementById('employeeForm');
  const status = document.getElementById('status');
  const { jsPDF } = window.jspdf || {};

  const value = (data, key, fallback = '—') => String(data.get(key) || fallback).trim();
  const dateText = (raw) => {
    if (!raw) return 'To be confirmed';
    const d = new Date(`${raw}T00:00:00`);
    return Number.isNaN(d.getTime()) ? raw : d.toLocaleDateString('en-IN', {day:'2-digit',month:'long',year:'numeric'});
  };
  const money = (amount) => new Intl.NumberFormat('en-IN', {style:'currency',currency:'INR',maximumFractionDigits:2}).format(Number(amount));
  const safeFile = (s) => s.replace(/[^a-z0-9_-]+/gi, '_').replace(/^_+|_+$/g, '');

  function addHeader(doc, pageNo) {
    doc.setFillColor(16,41,77); doc.rect(0,0,210,8,'F');
    doc.setTextColor(16,41,77); doc.setFont('helvetica','bold'); doc.setFontSize(10);
    doc.text('ETUNES EXPERIENCE', 20, 19);
    doc.setTextColor(102,117,138); doc.setFont('helvetica','normal'); doc.setFontSize(7);
    doc.text('E-TUNES EXPERIENCE MANAGEMENT', 20, 24);
    doc.setDrawColor(210,220,232); doc.line(20,29,190,29);
    doc.setTextColor(115,128,145); doc.setFontSize(7);
    doc.text('CONFIDENTIAL • HUMAN RESOURCES',20,286);
    doc.text(`PAGE ${pageNo} OF 2`,190,286,{align:'right'});
  }
  function section(doc, title, body, y, maxWidth=170) {
    const bodyLines = doc.splitTextToSize(body, maxWidth);
    const needed = 5 + bodyLines.length * 4.1 + 4;
    if (y + needed > 273) return {y, overflow:true};
    doc.setTextColor(27,69,112); doc.setFont('helvetica','bold'); doc.setFontSize(9.2); doc.text(title,20,y);
    doc.setTextColor(40,48,59); doc.setFont('helvetica','normal'); doc.setFontSize(8.2); doc.text(bodyLines,20,y+5.2,{lineHeightFactor:1.25});
    return {y:y+needed,overflow:false};
  }
  function createPdf(data) {
    if (!jsPDF) throw new Error('PDF library did not load. Check your internet connection and refresh the page.');
    const doc = new jsPDF({unit:'mm',format:'a4'});
    const name = value(data,'name');
    const salary = Number(value(data,'monthly_salary','0'));
    const employeeId = value(data,'employee_id');
    const joining = dateText(value(data,'joining_date',''));
    const issued = dateText(value(data,'issue_date',''));
    const designation = value(data,'designation');
    const department = value(data,'department');
    const location = value(data,'work_location');
    addHeader(doc,1);
    doc.setTextColor(16,41,77); doc.setFont('helvetica','bold'); doc.setFontSize(14);
    doc.text('LETTER OF APPOINTMENT',105,39,{align:'center'});
    const cells = [
      ['EMPLOYEE ID',employeeId],['EMPLOYEE NAME',name],['DATE OF JOINING',joining],
      ['ISSUE DATE',issued],['DESIGNATION',designation],['DEPARTMENT',department]
    ];
    let y=46; const cw=85, ch=13;
    cells.forEach((c,i)=>{const col=i%2,row=Math.floor(i/2),x=20+col*85,yy=y+row*ch;doc.setDrawColor(210,220,232);doc.setFillColor(249,251,253);doc.rect(x,yy,cw,ch,'FD');doc.setFont('helvetica','bold');doc.setFontSize(6.3);doc.setTextColor(102,117,138);doc.text(c[0],x+3,yy+4);doc.setFont('helvetica','bold');doc.setFontSize(8);doc.setTextColor(35,47,62);doc.text(doc.splitTextToSize(String(c[1]),cw-6),x+3,yy+9);});
    y=91;
    doc.setFont('helvetica','normal');doc.setFontSize(8.4);doc.setTextColor(40,48,59);
    doc.text(`Dear ${name},`,20,y); y+=6;
    const intro=`We are pleased to offer you the position of ${designation} in the ${department} department at E-Tunes Experience Management. Your joining date is ${joining}, and your work location will be ${location}.`;
    const introLines=doc.splitTextToSize(intro,170);doc.text(introLines,20,y);y+=introLines.length*4.2+3;
    const firstSections=[
      ['1. Compensation',`Your gross monthly salary will be ${money(salary)}, equivalent to ${money(salary*12)} over 12 months before applicable deductions. Salary is scheduled for payment on the 15th of each month, subject to payroll processing and applicable banking holidays.`],
      ['2. Probation Period','Your initial probation period will be three months from your joining date. Your performance, conduct, attendance and suitability will be reviewed. Confirmation or any extension will be communicated in writing, subject to applicable law.'],
      ['3. Working Days and Weekly Off','The normal schedule is six working days followed by one weekly off, according to the communicated roster and applicable working-hour and weekly-rest requirements. Your reporting time and weekly-off schedule will be communicated by your manager.'],
      ['4. Leave and Holidays',"Leave should be requested in advance and approved by your manager, except where emergencies require otherwise. Festival or other discretionary holidays are subject to the company's announced holiday calendar and approval rules. Statutory holidays, weekly rest and leave required by applicable law will be provided as required by law."],
      ['5. Key Roles and Responsibilities',"Your responsibilities may include handling customer enquiries, explaining the company's products or services, generating and following up on leads, coordinating appointments or site visits, maintaining customer and lead records in the company's CRM or other systems, preparing reports, supporting sales and business development, and performing other reasonable duties related to your position."]
    ];
    for (const [t,b] of firstSections) {const r=section(doc,t,b,y);if(r.overflow)throw new Error('The employee details make page 1 too long. Shorten the name, designation or department.');y=r.y;}
    doc.addPage(); addHeader(doc,2); y=40;
    const secondSections=[
      ['6. Medical Insurance Deduction',"A sum of Rs. 300 per month is proposed to be deducted from your salary towards the company's medical insurance arrangement after successful completion of your three-month probation period. Any deduction will be itemised and applied only where permitted by applicable law and with any required employee authorisation or consent. Coverage, eligibility, exclusions and terms will be communicated separately."],
      ['7. Conduct and Confidentiality','You are expected to maintain professional conduct, protect confidential company and client information, follow reasonable and lawful workplace instructions, and comply with applicable company policies. Confidential information must not be disclosed or used for unauthorised purposes during or after employment.'],
      ['8. Notice and Separation','Notice requirements during probation and after confirmation, including any applicable notice period or payment in lieu, will be governed by the written employment policy and applicable law. The applicable notice period must be confirmed in writing. Final settlement and return of company property will be handled according to applicable policy and law.'],
      ['9. General Conditions','This offer is subject to verification of the information and documents supplied by you and completion of applicable joining formalities. Changes to these terms must be made in writing by an authorised company representative. Nothing in this letter overrides applicable employment law.']
    ];
    for (const [t,b] of secondSections) {const r=section(doc,t,b,y);if(r.overflow)throw new Error('The letter terms overflow page 2.');y=r.y;}
    y+=2;doc.setFont('helvetica','normal');doc.setFontSize(8.2);doc.setTextColor(40,48,59);
    const accept='Please review the terms of this offer. By signing below, both parties acknowledge the offer and the employee\'s acceptance of its terms.';
    const acceptLines=doc.splitTextToSize(accept,170);doc.text(acceptLines,20,y);y+=acceptLines.length*4+5;
    doc.setFont('helvetica','bold');doc.setFontSize(9.5);doc.setTextColor(27,69,112);doc.text('OFFER ACCEPTANCE AND AUTHORISATION',20,y);y+=7;
    const boxY=y, boxH=54, boxW=83;
    doc.setDrawColor(205,217,230);doc.setFillColor(243,247,251);doc.rect(20,boxY,boxW,boxH,'FD');doc.rect(107,boxY,boxW,boxH,'FD');
    doc.setFont('helvetica','bold');doc.setFontSize(7.3);doc.setTextColor(27,69,112);doc.text('FOR E-TUNES EXPERIENCE MANAGEMENT',24,boxY+7);
    doc.setFont('helvetica','bold');doc.setFontSize(8);doc.setTextColor(35,47,62);doc.text('Aqeeb Shariff',24,boxY+28);
    doc.setFont('helvetica','normal');doc.setFontSize(7.5);doc.text('Human Resources',24,boxY+33);doc.text('E-Tunes Experience Management',24,boxY+38);doc.text('Admin@etuneconsulting.in',24,boxY+43);doc.text('+91 9066772453',24,boxY+48);
    doc.setFont('helvetica','bold');doc.setFontSize(7.3);doc.setTextColor(27,69,112);doc.text('ACCEPTED BY THE EMPLOYEE',111,boxY+7);
    doc.setDrawColor(110,125,145);doc.line(111,boxY+31,185,boxY+31);
    doc.setFont('helvetica','normal');doc.setFontSize(7.5);doc.setTextColor(70,82,98);doc.text(name,111,boxY+36);doc.text('Employee Signature',111,boxY+41);doc.text('Date: __________________',111,boxY+48);
    const filename=`Appointment_Letter_${safeFile(name)}_${safeFile(employeeId)}.pdf`;
    doc.save(filename);
  }

  form.addEventListener('submit',(event)=>{
    event.preventDefault(); status.textContent='';
    if(!form.reportValidity()) return;
    const data=new FormData(form);
    const salary=Number(data.get('monthly_salary'));
    if(!Number.isFinite(salary)||salary<=0){status.textContent='Enter a valid salary greater than zero.';return;}
    try{createPdf(data);status.textContent='Your appointment letter PDF has been generated.';}
    catch(error){status.textContent=error.message||'Unable to generate the PDF.';}
  });
  form.addEventListener('reset',()=>{status.textContent='';});
  const issue=form.elements.issue_date;
  if(issue) issue.value=new Date().toISOString().slice(0,10);
})();
