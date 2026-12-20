'use strict';
(() => {
const $ = id => document.getElementById(id);
const banner = $('harby-health'), panel = $('hh-panel'), nav = $('hh-tools');
if (!banner || !panel || !nav) return;
let cleanup = () => {};
const currentLanguage = () => document.documentElement.lang==='ar'?'ar':'en';
let previous = '';
function render(){
const locale=currentLanguage(); if(locale===previous)return; previous=locale; cleanup();
const B=(ar,en)=>locale==='ar'?ar:en;
banner.lang=locale; banner.dir=B('rtl','ltr');
banner.querySelector('.hh-kicker').textContent=B('صيدلية حربي','Harby Pharmacy');
$('harby-health-title').textContent=B('صحتك في دقيقة','Your Health in a Minute');
banner.querySelector('.hh-banner p:last-child').textContent=B('8 أدوات مجانية من صيدلية حربي','8 free tools from Harby Pharmacy');
nav.setAttribute('aria-label',B('أدوات الصحة','Health tools'));
banner.querySelector('.hh-note').textContent=B('النتائج للتوعية فقط، مش تشخيص ولا بديل عن الطبيب. الحساب بيتم على جهازك. الموقع ما بيحفظش قراءاتك ولا بيبعتها تلقائيًا. بنعدّ فتح الأداة بس، مش القراءات أو النتائج.','For education only, not a diagnosis or a substitute for medical advice. Calculations run on your device. The site does not save your readings or send them automatically. Only tool openings are counted, not readings or results.');
const preview=banner.querySelector('.hh-review');
if(preview)preview.textContent=preview.dataset.status==='reviewed'?B('راجعها د. مايكل','Reviewed by Dr. Michael'):B('نسخة تجريبية لمراجعة د. مايكل. المحتوى لسه ما اتراجعش، وما تستخدمش النسخة دي لاتخاذ قرار طبي.','Staging preview for Dr. Michael. This content is awaiting review. Do not use this preview to make a medical decision.');
let active = ''; nav.replaceChildren();
const sources = {
  bmi: [B("CDC: تصنيفات مؤشر كتلة الجسم للبالغين","CDC: Adult BMI categories"),'https://www.cdc.gov/bmi/adult-calculator/bmi-categories.html'],
  glucose: [B("NIDDK: اختبارات قياس وتشخيص السكر","NIDDK: Diabetes tests and diagnosis"),'https://www.niddk.nih.gov/health-information/diabetes/overview/tests-diagnosis'],
  low: [B("CDC: انخفاض سكر الدم","CDC: Low blood sugar"),'https://www.cdc.gov/diabetes/treatment/treatment-low-blood-sugar-hypoglycemia.html'],
  dka: [B("CDC: علامات الارتفاع الطارئ للسكر","CDC: Warning signs of dangerously high blood sugar"),'https://cdc.gov/diabetes/about/diabetic-ketoacidosis.html'],
  bp: [B("جمعية القلب الأمريكية: فهم قراءات ضغط الدم","American Heart Association: Understanding blood pressure readings"),'https://www.heart.org/en/health-topics/high-blood-pressure/understanding-blood-pressure-readings'],
  bpUrgent: [B("جمعية القلب الأمريكية: متى يكون ارتفاع الضغط طارئًا؟","American Heart Association: When high blood pressure is an emergency"),'https://www.heart.org/en/health-topics/high-blood-pressure/understanding-blood-pressure-readings/when-to-call-911-for-high-blood-pressure'],
  bpLow: [B("جمعية القلب الأمريكية: انخفاض ضغط الدم","American Heart Association: Low blood pressure"),'https://www.heart.org/en/health-topics/high-blood-pressure/the-facts-about-high-blood-pressure/low-blood-pressure-when-blood-pressure-is-too-low'],
  hb: [B("منظمة الصحة العالمية، ٢٠٢٤: الحدود المرجعية للهيموجلوبين","World Health Organization (2024): Hemoglobin cutoffs"),'https://www.ncbi.nlm.nih.gov/books/NBK602183/table/fm-ch1.tab1/?report=objectonly'],
  lipids: [B("MedlinePlus: مستويات الكوليسترول والدهون","MedlinePlus: Cholesterol and lipid levels"),'https://medlineplus.gov/cholesterollevelswhatyouneedtoknow.html'],
  due: [B("الكلية الأمريكية لأطباء النساء والتوليد: تقدير موعد الولادة","American College of Obstetricians and Gynecologists: Estimating the due date"),'https://www.acog.org/clinical/guidance/committee-opinion/2017/05/methods-for-estimating-the-due-date/'],
  a1c: [B("جمعية السكري الأمريكية: تحويل التراكمي إلى متوسط السكر","American Diabetes Association: A1C to estimated average glucose"),'https://professional.diabetes.org/glucose_calc'],
  fever: [B("مراجعة لمراجع جرعات خافضات الحرارة للأطفال","Review of guidelines for fever reducer doses in children"),'https://pmc.ncbi.nlm.nih.gov/articles/PMC5642818/'],
  feverSafety: [B("NICE: التعامل مع السخونية عند الأطفال","NICE: Fever in young children"),'https://www.nice.org.uk/guidance/NG143/chapter/recommendations'],
  feverHome: [B("NHS: السخونية عند الأطفال","NHS: Fever in children"),'https://www.nhs.uk/symptoms/fever-in-children/']
};
const item = (tag, text, className) => {
  const x = document.createElement(tag);
  if (text !== undefined) x.textContent = text;
  if (className) x.className = className;
  return x;
};
const N = (label, min, max) => ({label, min, max});
const S = (label, options) => ({label, options});
const D = label => ({label, date:true});
const val = (label, body, note='', level='normal', extra=[]) => ({label, body, note, level, extra});
const format = (x,d=1) => new Intl.NumberFormat(B('ar-EG','en-US'),{maximumFractionDigits:d,useGrouping:false}).format(x);
const fmt = (x,d=1) => '\u2066'+format(x,d)+'\u2069';
const fail = msg => { throw new Error(msg || B("راجع القيم واكتبها بالوحدات الموضحة.","Check the values and use the units shown.")); };
const scope = B("المقارنة للبالغين غير الحوامل فقط. لو إنت حامل أو أقل من ١٨ سنة، اسأل الطبيب عن المرجع المناسب.","For nonpregnant adults only. If you are pregnant or under 18, ask a clinician which reference applies.");
const emergencies = B("لو عندك أعراض شديدة زي ألم صدر، ضيق نفس، إغماء أو ضعف مفاجئ، اتصل بالإسعاف في مصر على ١٢٣. ما تستناش رد واتساب.","If symptoms are severe, such as chest pain, shortness of breath, fainting or sudden weakness, call an ambulance in Egypt on 123. Do not wait for a WhatsApp reply.");
const civilDay = () => new Intl.DateTimeFormat('en-CA',{timeZone:'Africa/Cairo', year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
const isoMillis = str => {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(str)) fail(B("اختار تاريخ صحيح.","Choose a valid date."));
  const t = Date.parse(str+'T00:00:00Z');
  if (!Number.isFinite(t) || new Date(t).toISOString().slice(0,10)!==str) fail(B("اختار تاريخ صحيح.","Choose a valid date."));
  return t;
};
const dayMS = 86400000;
const tools = {
  bmi:{ title:B("مؤشر كتلة الجسم","Body mass index (BMI)"), note:B("للبالغين من سن ٢٠ سنة، ومش مناسب أثناء الحمل. المؤشر تقدير عام ومش بيقيس دهون الجسم مباشرة.","For adults aged 20 and older who are not pregnant. BMI is a screening measure and does not directly measure body fat."), fields:{height:N(B("الطول (سم)","Height (cm)"),80,260),weight:N(B("الوزن (كجم)","Weight (kg)"),15,450)}, calc({height,weight}){
    const x=weight/(height/100)**2;
    const c=x<18.5?B("أقل من النطاق المرجعي","Below the reference range"):x<25?B("في نطاق الوزن الصحي","In the healthy weight range"):x<30?B("زيادة وزن حسب المؤشر","In the overweight range"):B("في نطاق السمنة حسب المؤشر","In the obesity range");
    return val(B("مؤشر كتلة الجسم: ","BMI: ")+fmt(x,2),c,B("الرقم ما بيقولش كل حاجة عن صحتك. الأكل المتوازن والحركة المناسبة ليك عادات مفيدة. لو وزنك بيتغير من غير سبب أو عندك سؤال، راجع الطبيب.","BMI is only one measure of health. Balanced meals and physical activity suited to you can help. See a clinician if your weight is changing without an obvious cause or you have questions."));
  }},
  glucose:{title:B("قراءة السكر","Blood sugar"),note:scope+B(" الاختبار المخبري الصايم بيكون بعد ٨ ساعات على الأقل من غير أكل أو شرب غير المياه. جهاز البيت مش أداة تشخيص."," A fasting laboratory test is done after at least 8 hours with only water. A home meter cannot diagnose diabetes."),fields:{type:S(B("نوع القراءة","Reading type"),[['fasting',B("سكر صايم","Fasting glucose")],['random',B("سكر عشوائي / بعد وجبة عادية","Random glucose / after a regular meal")]]),x:N(B("السكر (مجم/دل)","Blood sugar (mg/dL)"),10,1000)},calc({type,x}){
    const head=B("السكر: ","Blood sugar: ")+fmt(x)+B(" مجم/دل"," mg/dL");
    if(x<55) return val(head,B("دي قراءة منخفضة جدًا. اطلب مساعدة طبية عاجلة، خصوصًا لو الشخص مش مركز، مش قادر يبلع أو فقد الوعي.","This reading is very low. Get urgent medical help, especially if the person is confused, cannot swallow or has passed out."),emergencies,'emergency',[sources.low]);
    if(x<70) return val(head,B("دي قراءة منخفضة. لو عندك خطة للتعامل مع هبوط السكر من طبيبك، اتبعها دلوقتي. لو الأعراض شديدة أو القراءة ما اتحسّنتش، اطلب مساعدة طبية عاجلة.","This reading is low. Follow your clinician's low-glucose plan now if you have one. Get urgent medical help if symptoms are severe or the reading does not improve."),emergencies,'urgent',[sources.low]);
    if(x>=300) return val(head,B("دي قراءة عالية جدًا. لو السكر فضل ٣٠٠ أو أكتر، أو في ترجيع مستمر، صعوبة تنفس أو ريحة نفس زي الفاكهة، اتجه للطوارئ فورًا.","This reading is very high. Go to emergency care right away if your glucose stays at 300 mg/dL or above, or if you have persistent vomiting, trouble breathing, or fruity-smelling breath."),B("لو في أعراض طارئة، اتصل بالإسعاف وما تستناش رد واتساب.","If you have emergency symptoms, call an ambulance. Do not wait for a WhatsApp reply."),'emergency',[sources.dka]);
    if(type==='random'){
      if(x>=200) return val(head,B("القراءة العشوائية دي مرتفعة وتستاهل تواصل مع الطبيب، خصوصًا مع عطش شديد أو تبول متكرر.","This random reading is high and is worth discussing with a clinician, especially if you are very thirsty or urinating often."),B("ما فيش نطاق تشخيصي موحّد بعد وجبة عادية، والرقم وحده مش تشخيص.","There is no standard diagnostic range for glucose after a regular meal. The number alone is not a diagnosis."));
      return val(head,B("ما فيش نطاق تشخيصي موحّد للسكر العشوائي بعد وجبة عادية.","There is no standard diagnostic range for a random glucose reading after a regular meal."),B("قراءة أقل من ٢٠٠ ما تستبعدش السكري. اسأل طبيبك عن الفحص المناسب لو عندك أعراض أو الأرقام بتتكرر.","A reading below 200 does not rule out diabetes. Ask a clinician about testing if you have symptoms or recurring concerns."));
    }
    const c=x<100?B("أقل من حد ١٠٠ في مقارنة السكر المخبري الصايم.","Below the laboratory fasting threshold of 100."):x<126?B("بين ١٠٠ وأقل من ١٢٦: أعلى من النطاق المخبري المعتاد للصايم.","100 to below 126: above the usual fasting laboratory range."):B("١٢٦ أو أكتر: فوق الحد المرجعي المخبري للصايم. راجع الطبيب لعمل فحص تأكيدي.","126 or higher: above the fasting laboratory reference threshold. See a clinician for confirmatory testing.");
    return val(head,c,B("القراءة الواحدة أو قراءة جهاز البيت ما تشخّصش السكر. لو عندك سكري، امشِ على الأهداف اللي حددها طبيبك.","One reading or a home meter cannot diagnose diabetes. If you have diabetes, follow the targets set by your care team."));
  }},
  bp:{title:B("قراءة ضغط الدم","Blood pressure"),note:scope+B(" اقعد مرتاح وخلي إيدك مسنودة وقت القياس. قراءة واحدة مش كفاية للتشخيص."," Sit comfortably with your arm supported. One reading is not enough for a diagnosis."),fields:{sys:N(B("الرقم الكبير: الانقباضي (ملم زئبق)","Top number: systolic (mm Hg)"),40,300),dia:N(B("الرقم الصغير: الانبساطي (ملم زئبق)","Bottom number: diastolic (mm Hg)"),20,200)},calc({sys,dia}){
    if(!Number.isInteger(sys)||!Number.isInteger(dia)||sys<=dia) fail(B("اكتب رقمين صحيحين، والرقم الكبير لازم يكون أعلى من الصغير.","Enter whole numbers. The top number must be higher than the bottom number."));
    const head=B("الضغط: ","Blood pressure: ")+fmt(sys)+' / '+fmt(dia)+B(" ملم زئبق"," mm Hg");
    if(sys>180||dia>120) return val(head,B("لو في ألم صدر، ضيق نفس، ألم ظهر جديد، ضعف أو تنميل، أو تغيّر في النظر أو الكلام: اتصل بالإسعاف ١٢٣ فورًا. لو مفيش الأعراض دي، أعد القياس بعد دقيقة على الأقل؛ لو فضل عالي تواصل مع طبيب فورًا.","If you have chest pain, shortness of breath, new back pain, weakness or numbness, or changes in vision or speech, call an ambulance on 123 right away. Otherwise, repeat the measurement after at least one minute. If it stays this high, contact a clinician immediately."),B("ما تستناش رد واتساب لو في أعراض طارئة.","Do not wait for a WhatsApp reply if you have emergency symptoms."),'emergency',[sources.bpUrgent]);
    if((sys<90||dia<60)&&!(sys>=130||dia>=80)) return val(head,B("القراءة أقل من النطاق المعتاد للضغط في واحد من الرقمين. لو بتتكرر أو مع دوخة أو ضعف، كلم الطبيب.","One number is below the usual blood pressure range. Talk to a clinician if it happens repeatedly or you feel dizzy or weak."),emergencies,'urgent',[sources.bpLow]);
    const c=sys>=140||dia>=90?B("في نطاق ارتفاع الضغط (المرحلة الثانية)","In the stage 2 high blood pressure range"):sys>=130||dia>=80?B("في نطاق ارتفاع الضغط (المرحلة الأولى)","In the stage 1 high blood pressure range"):sys>=120?B("أعلى من النطاق الطبيعي","In the elevated range"):B("في النطاق الطبيعي","In the normal range");
    return val(head,c+B(" حسب تصنيف جمعية القلب الأمريكية."," under American Heart Association categories."),B("دي مقارنة مش تشخيص. لو القراءة مرتفعة بشكل متكرر، وري القراءات لطبيبك.","This is a reference comparison, not a diagnosis. Show your clinician your readings if they are repeatedly high."));
  }},
  hb:{title:B("قراءة الهيموجلوبين","Hemoglobin"),note:B("قارن نتيجة التحليل بحد منظمة الصحة العالمية لفئتك. انخفاض الهيموجلوبين ما يحددش السبب، والمقارنة ما تغنيش عن تقرير المعمل.","Compare your lab result with the WHO cutoff for your group. Low hemoglobin does not tell you the cause. Use the lab report and clinical advice."),fields:{group:S(B("الفئة","Group"),[['s1',B("طفل من ٦ إلى ٢٣ شهر","Child aged 6 to 23 months")],['s2',B("طفل من ٢٤ إلى ٥٩ شهر","Child aged 24 to 59 months")],['s3',B("طفل من ٥ إلى ١١ سنة","Child aged 5 to 11 years")],['s4',B("من ١٢ إلى ١٤ سنة، من غير حمل","Age 12 to 14, not pregnant")],['male',B("ذكر من ١٥ إلى ٦٥ سنة","Male, age 15 to 65")],['female',B("أنثى من ١٥ إلى ٦٥ سنة، غير حامل","Female, age 15 to 65, not pregnant")],['p1',B("حمل: أول ٣ شهور","Pregnancy: first trimester")],['p2',B("حمل: الشهور ٤ إلى ٦","Pregnancy: second trimester")],['p3',B("حمل: آخر ٣ شهور","Pregnancy: third trimester")],['other',B("أقل من ٦ شهور / أكبر من ٦٥ سنة / غير متأكد","Under 6 months / over 65 / not sure")]]),unit:S(B("وحدة نتيجة التحليل","Unit on the lab report"),[['dl',B("جم/دل (g/dL)","Grams per deciliter (g/dL)")],['l',B("جم/لتر (g/L)","Grams per liter (g/L)")]]),x:N(B("الهيموجلوبين (اكتب الرقم زي ما هو في التحليل)","Hemoglobin (enter the number on the report)"),1,250)},calc({group,unit,x}){
    const converted=unit==='l'?x/10:x;
    if(converted<1||converted>25) fail(B("راجع وحدة القياس والرقم المكتوب في تقرير التحليل.","Check the unit and the number on your lab report."));
    const head=B("الهيموجلوبين: ","Hemoglobin: ")+fmt(x)+(unit==='l'?B(" جم/لتر"," g/L"):B(" جم/دل"," g/dL"));
    const cut={s1:10.5,s2:11,s3:11.5,s4:12,male:13,female:12,p1:11,p2:10.5,p3:11}[group];
    if(cut===undefined) return val(head,B("المقارنة دي مش متاحة للفئة المختارة. اعرض النتيجة على الطبيب أو المعمل.","A reference comparison is not available for this group. Show the result to your clinician or lab."));
    const shown=unit==='l'?cut*10:cut;
    return val(head,(converted<cut?B("القراءة أقل من","The reading is below the cutoff of"):B("القراءة عند الحد المرجعي أو أعلى منه. الحد هو","The reading is at or above the reference cutoff of"))+' '+fmt(shown)+(unit==='l'?B(" جم/لتر"," g/L"):B(" جم/دل"," g/dL"))+B(" للفئة المختارة."," for the group selected."),B("لو القراءة منخفضة، اسأل الطبيب عن السبب. ما تبدأش علاج أو مكمل حديد لمجرد الرقم.","If your reading is low, ask a clinician about the cause. Do not start treatment or iron supplements based on this number alone."),converted<cut?'urgent':'normal');
  }},
  lipids:{title:B("الكوليسترول والدهون","Cholesterol and lipids"),note:B("مقارنة مرجعية من سن ٢٠ سنة. أهدافك الشخصية ممكن تختلف حسب تاريخك الصحي وأدوية القلب. قارن كل رقم بالوحدة المكتوبة.","Reference values from age 20. Your personal targets may depend on your health history and heart medications. Check the unit on your report."),fields:{kind:S(B("اختار التحليل","Choose a lab test"),[['total',B("الكوليسترول الكلّي","Total cholesterol")],['ldl',B("الكوليسترول الضار LDL","LDL cholesterol")],['tg',B("الدهون الثلاثية","Triglycerides")],['hdlM',B("الكوليسترول النافع HDL (رجل)","HDL cholesterol (men)")],['hdlF',B("الكوليسترول النافع HDL (امرأة)","HDL cholesterol (women)")]]),x:N(B("النتيجة (مجم/دل)","Result (mg/dL)"),1,2000)},calc({kind,x}){
    const meta={total:[B("الكوليسترول الكلّي","Total cholesterol"),200],ldl:[B("الكوليسترول الضار LDL","LDL cholesterol"),100],tg:[B("الدهون الثلاثية","Triglycerides"),150],hdlM:[B("الكوليسترول النافع HDL","HDL cholesterol"),40],hdlF:[B("الكوليسترول النافع HDL","HDL cholesterol"),50]}[kind];
    const [name,ref]=meta, h=kind.startsWith('hdl');
    const c=h?(x<ref?B("أقل من الحد المرجعي الأدنى ","Below the lower reference level of ")+fmt(ref):x>=60?B("في النطاق المفضّل: ٦٠ أو أكتر","In the preferred range: 60 or higher"):B("مش أقل من الحد المرجعي الأدنى ","Not below the lower reference level of ")+fmt(ref)+B("، و٦٠ أو أكتر مفضّل","; 60 or higher is preferred")):(x<ref?B("أقل من الحد المرجعي العام ","Below the general reference level of "):B("عند الحد المرجعي العام أو أكتر منه: ","At or above the general reference level of "))+fmt(ref);
    return val(name+': '+fmt(x)+B(" مجم/دل"," mg/dL"),c+B(" مجم/دل."," mg/dL."),B("القراءة ما تشخّصش حالة لوحدها. لو خارج النطاق، اعرض التحليل على طبيبك بدل ما تغيّر العلاج بنفسك.","One result is not a diagnosis. If it is outside the reference range, show your clinician instead of changing treatment yourself."));
  }},
  due:{title:B("موعد الولادة المتوقع","Estimated due date"),note:B("تقدير على أساس دورة منتظمة مدتها ٢٨ يوم. لو الدورة مش منتظمة، التاريخ مش أكيد، أو الحمل بالتلقيح المساعد، اعتمدي على الطبيب والسونار.","This estimate assumes a regular 28-day cycle. If your periods are irregular, the date is uncertain, or you conceived using assisted reproduction, rely on your maternity care team and ultrasound."),fields:{date:D(B("أول يوم في آخر دورة شهرية","First day of your last period"))},calc({date}){
    const t=isoMillis(date), now=isoMillis(civilDay());
    if(t>now||now-t>315*dayMS) fail(B("اختاري تاريخ سابق ومش أقدم من ٤٥ أسبوع. لو تاريخ الدورة مش أكيد، ارجعي للطبيب.","Choose a past date no more than 45 weeks ago. Ask your clinician if you are unsure of the date."));
    const due=new Intl.DateTimeFormat(B('ar-EG','en-US'),{day:'numeric',month:'long',year:'numeric',timeZone:'UTC',calendar:'gregory'}).format(new Date(t+280*dayMS));
    return val(B("موعد الولادة المتوقع: ","Estimated due date: ")+due,B("ده تقدير بإضافة ٢٨٠ يوم لأول يوم في آخر دورة.","This estimate adds 280 days to the first day of your last period."),B("السونار في أول ٣ شهور هو الأدق لتأكيد عمر الحمل. لو الموعد عدى أو عندك قلق، تواصلي مع طبيب النساء.","A first-trimester ultrasound is the most accurate way to confirm gestational age. Contact your maternity care team if the date has passed or you have concerns."));
  }},
  a1c:{title:B("تحويل السكر التراكمي","A1C to average glucose"),note:B("بيحوّل نتيجة HbA1c من المعمل لمتوسط سكر تقديري، مش قراءة حالية. النطاق هنا من ٦٪ إلى ١٠٪ حسب الجدول المرجعي المعروض.","Converts a lab HbA1c result to estimated average glucose, not your current glucose. This tool uses 6% to 10% as its range, based on the reference table."),fields:{x:N(B("نتيجة السكر التراكمي HbA1c (%)","HbA1c result (%)"),6,10)},calc({x}){
    const avg=28.7*x-46.7;
    return val(B("متوسط السكر التقديري: ","Estimated average glucose: ")+fmt(Math.round(avg),0)+B(" مجم/دل"," mg/dL"),B("التقدير مبني على نتيجة التراكمي ","Estimate based on an HbA1c of ")+fmt(x)+B("٪ خلال نحو ٣ شهور.","% over roughly three months."),B("الرقم مش هدف علاج. بعض الحالات، زي أنواع من الأنيميا أو مشاكل الهيموجلوبين، ممكن تأثر على دقة التراكمي. ما تغيّرش علاجك بناءً على التحويل.","This number is not a treatment target. Some types of anemia and hemoglobin conditions can affect A1C accuracy. Do not change treatment based on this estimate."));
  }},
  fever:{title:B("السخونية عند الأطفال","Fever in children"),note:B("معلومات عامة عن جرعة واحدة من خافض حرارة بالفم، مش وصفة. الآلة ما بتختارش الدواء أو الجرعة المناسبة لطفلك، وما بتحسبش الملليلتر أو مواعيد الجرعات.","General information about a single oral dose of a fever reducer, not a prescription. This tool does not choose a medicine or dose for your child or calculate mL or dosing times."),fields:{age:S(B("سن الطفل","Child's age"),[['newborn',B("أقل من ٣ شهور","Under 3 months")],['infant',B("من ٣ لأقل من ٦ شهور","3 to under 6 months")],['toddler',B("من ٦ شهور لأقل من سنتين","6 months to under 2 years")],['child',B("من سنتين إلى ١١ سنة","2 to 11 years")],['older',B("١٢ سنة أو أكتر","12 years or older")]]),danger:S(B("علامات طارئة: صعوبة تنفس، صعب يصحى، تشنج، أو طفح ما بيختفيش بالضغط","Emergency signs: trouble breathing, difficulty waking, a seizure, or a rash that does not fade when pressed"),[['yes',B("نعم أو مش متأكد","Yes or not sure")],['no',B("مفيش أي علامة من دول","None of these signs")]]),special:S(B("مرض مزمن أو أدوية منتظمة، حساسية، ربو، جفاف، أو جديري مائي؟","Any chronic illness, regular medication, allergy, asthma, dehydration or chickenpox?"),[['yes',B("نعم أو مش متأكد","Yes or not sure")],['no',B("لا","No")]]),drug:S(B("المادة الفعالة لو معاك العبوة","Active ingredient on the package"),[['paracetamol',B("باراسيتامول فقط","Paracetamol only")],['ibuprofen',B("إيبوبروفين فقط","Ibuprofen only")],['unknown',B("مش متأكد / دواء فيه أكتر من مادة","Not sure / more than one ingredient")]]),weight:N(B("وزن الطفل الحالي (كجم)، لو عمره من سنتين إلى ١١ سنة","Current weight (kg), for children aged 2 to 11"),8,40)},calc({age,danger,special,drug,weight}){
    const refs=[sources.feverSafety,sources.feverHome];
    if(danger==='yes') return val(B("محتاج تقييم طبي عاجل","Urgent medical assessment needed"),B("لو في صعوبة في التنفس، الطفل صعب يصحى، تشنج، أو طفح ما بيختفيش لما تضغط عليه، اتصل بالإسعاف ١٢٣.","If the child has trouble breathing, is hard to wake, has a seizure, or has a rash that does not fade when pressed, call an ambulance on 123."),B("ما تستناش رد واتساب.","Do not wait for a WhatsApp reply."),'emergency',refs);
    if(age==='newborn') return val(B("مفيش جرعة محسوبة","No dose calculated"),B("لو الرضيع أقل من ٣ شهور وعنده حرارة ٣٨° أو أكتر، أو شاكك إن عنده سخونية، اطلب تقييم طبي عاجل دلوقتي.","For a baby under 3 months with a temperature of 38°C or higher, or if you think they have a fever, get urgent medical assessment now."),B("لو في علامات طارئة اتصل بالإسعاف؛ ما تستناش رد واتساب.","Call an ambulance for emergency signs. Do not wait for a WhatsApp reply."),'emergency',refs);
    if(age==='infant') return val(B("مفيش جرعة محسوبة","No dose calculated"),B("لو عمره من ٣ لأقل من ٦ شهور وحرارته ٣٩° أو أكتر، أو شاكك إن حرارته عالية، كلم طبيب الأطفال فورًا.","For a baby aged 3 to under 6 months with a temperature of 39°C or higher, or if you think they have a high temperature, contact a pediatric clinician immediately."),B("الأداة ما بتعرضش جرعة للرضع.","This tool does not display a dose for babies."),'urgent',refs);
    if(age!=='child'||special!=='no'||drug==='unknown') return val(B("مفيش جرعة محسوبة","No dose calculated"),B("اسأل الصيدلي أو طبيب الأطفال، وخلي معاك اسم الدواء وتركيزه والوزن الحالي للطفل.","Ask a pharmacist or pediatric clinician. Have the medicine name, strength and your child's current weight available."),B("لو في أعراض شديدة، اطلب مساعدة طبية فورًا، مش واتساب.","If symptoms are severe, get medical help right away rather than waiting for WhatsApp."),'urgent',refs);
    if(!weight) fail(B("اكتب وزن الطفل الحالي بالكيلوجرام علشان تعرض المقارنة.","Enter the child's current weight in kilograms to see the reference range."));
    const para=drug==='paracetamol';
    const n=para?B("الباراسيتامول","paracetamol"):B("الإيبوبروفين","ibuprofen");
    const lo=(para?10:5)*weight, hi=(para?15:10)*weight;
    return val(B("الجرعة المعتادة من ","Usual ")+n+B(" (جرعة واحدة): من "," dose (one dose): ")+fmt(lo,3)+B(" إلى "," to ")+fmt(hi,3)+B(" مجم"," mg"),
      B("النطاق للتوعية فقط: ","Reference range for education: ")+(para?B("١٠ إلى ١٥","10 to 15"):B("٥ إلى ١٠","5 to 10"))+B(" مجم لكل كجم. ده مش معناه إن أي جرعة في النطاق مناسبة لطفلك."," mg/kg. This does not mean every dose in the range is right for your child."),
      B("المجم وزن المادة الفعالة، مش ملليلتر. ما تستخدمش الرقم لوحده لتحديد كمية الشراب. اتأكد من العبوة والتركيز وتعليمات الاستخدام مع الصيدلي. ما تديش الدواين في نفس الوقت، وما تجمعش أدويتين فيهم نفس المادة الفعالة.","Milligrams measure the amount of the active ingredient, not milliliters. Do not use this number alone to decide how much liquid to give. Check the package, strength, and directions with a pharmacist. Do not give both medicines at the same time or combine products with the same active ingredient."),'normal',refs);
  }}
};
const order=['bmi','glucose','bp','hb','lipids','due','fever','a1c'];
const waBase='https://wa.me/201229801802';
function read(raw,def){
  if(def.date) return raw;
  if(def.options){ if(!def.options.some(([k])=>k===raw)) fail(B("اختار ","Select ")+def.label+'.'); return raw; }
  const n=raw.trim().replace(/[٠-٩]/g,d=>'٠١٢٣٤٥٦٧٨٩'.indexOf(d)).replace(/[۰-۹]/g,d=>'۰۱۲۳۴۵۶۷۸۹'.indexOf(d)).replace(/[٫,]/g,'.');
  if(!/^\d{1,4}(\.\d{1,3})?$/.test(n) || +n<def.min || +n>def.max) fail(B("راجع «","Check “")+def.label+B("». المجال المتاح: ","”. Accepted range: ")+fmt(def.min,3)+B(" إلى "," to ")+fmt(def.max,3)+'.');
  return +n;
}
function ext(a,label,url){a.textContent=label;a.href=url;a.target='_blank';a.rel='noopener noreferrer';a.referrerPolicy='no-referrer';return a;}
function whatsapp(w,result){
  const row=item('div',undefined,'hh-links');
  row.append(ext(item('a',undefined,'hh-action'),B("اسأل الصيدلي","Ask the pharmacist"),waBase)); w.append(row);
  if(!result || result.level==='emergency' || !result.share) return;
  const share=item('button',B("فتح واتساب مع النتيجة","Open WhatsApp with the result")); share.type='button'; row.append(share);
  share.addEventListener('click',()=>{
    const q=B("مساء الخير، عندي سؤال عن قراءة من أدوات صيدلية حربي: ","Hello, I have a question about this result from the Harby Pharmacy health tools: ")+result.label.replace(/[\u2066\u2069]/g,'');
    if(window.confirm(B("الخطوة دي هتفتح واتساب ومعاه النتيجة المكتوبة. واتساب هيستلمها ضمن الرابط، لكن الرسالة مش هتتبعت للصيدلية غير لو ضغطت إرسال. تحب تكمل؟","This opens WhatsApp with your result in the link. WhatsApp receives that text when you open it, but the pharmacy only gets the message if you tap Send. Continue?"))) window.open(waBase+'?text='+encodeURIComponent(q),'_blank','noopener,noreferrer');
  });
}
function display(id){
  const opener=nav.querySelector('[data-tool='+id+']');
  if(active===id){cleanup();opener?.focus();return;}
  active=id;
  window.harbyCountActivity?.({tool:id}); // Only the fixed tool code, never form state.
  const tool=tools[id];
  Array.from(nav.children).forEach(btn=>btn.setAttribute('aria-expanded',String(btn.dataset.tool===id)));
  panel.replaceChildren();panel.hidden=false;
  const title=item('h3',tool.title);title.tabIndex=-1;
  const bar=item('div',undefined,'hh-panel-bar');
  const closer=item('button',B('إغلاق الأداة','Close tool')); closer.type='button'; closer.id='hh-close-tool';
  closer.addEventListener('click',()=>{cleanup();opener?.focus();}); bar.append(title,closer);
  panel.append(bar,item('p',tool.note));
  
  const form=item('form');form.method='post';form.noValidate=true;form.autocomplete='off';
  const fields={};
  const adultGate={bmi:B("هل عمرك ٢٠ سنة أو أكتر ومش في فترة حمل؟","Are you 20 or older and not pregnant?"),glucose:B("هل عمرك ١٨ سنة أو أكتر ومش في فترة حمل؟","Are you 18 or older and not pregnant?"),bp:B("هل عمرك ١٨ سنة أو أكتر ومش في فترة حمل؟","Are you 18 or older and not pregnant?"),lipids:B("هل عمرك ٢٠ سنة أو أكتر ومش في فترة حمل؟","Are you 20 or older and not pregnant?")}[id];
  const defs=adultGate?{scope:S(adultGate,[['yes',B("نعم","Yes")],['no',B("لا أو مش متأكد","No or not sure")]]),...tool.fields}:tool.fields;
  for(const [key,def] of Object.entries(defs)){
    const label=item('label',undefined,'hh-field'); label.append(item('span',def.label));
    let inp;
    if(def.options){
      inp=item('select');
      const opt=item('option',B("اختار…","Choose…"));opt.value='';inp.append(opt);
      for(const [v,l] of def.options){const o=item('option',l);o.value=v;inp.append(o);}
    } else {
      inp=item('input');inp.type=def.date?'date':'text';inp.dir='ltr';
      if(def.date) inp.max=civilDay(); else {inp.inputMode='decimal';inp.maxLength=8;}
    }
    inp.id='hh-'+id+'-'+key;inp.required=true;inp.autocomplete='off';inp.spellcheck=false;
    label.append(inp);fields[key]=inp;form.append(label);
  }
  const calculate=item('button',B("اعرض النتيجة","Show result"),'hh-calc'); calculate.type='submit';form.append(calculate);
  const error=item('p',undefined,'hh-error');error.setAttribute('role','alert');error.hidden=true;
  const out=item('div');out.hidden=true;out.tabIndex=-1; out.setAttribute('role','region');out.setAttribute('aria-label',B("النتيجة","Result"));
  panel.append(form,error,out);
  const updateFields=()=>{
    if(adultGate){for(const [k,f] of Object.entries(fields)) if(k!=='scope')f.closest('label').hidden=fields.scope.value!=='yes';}
    if(id==='fever'){
      const child=fields.age.value==='child'&&fields.danger.value==='no';
      fields.special.closest('label').hidden=!child;
      fields.drug.closest('label').hidden=!child||fields.special.value!=='no';
      fields.weight.closest('label').hidden=fields.drug.closest('label').hidden||!['paracetamol','ibuprofen'].includes(fields.drug.value);
    }
  }; updateFields();
  form.addEventListener('input',()=>{out.replaceChildren();out.hidden=true;error.hidden=true;updateFields();});
  form.addEventListener('submit',e=>{
    e.preventDefault();out.replaceChildren();out.hidden=true;error.hidden=true;
    try{
      const values={}; for(const [k,field] of Object.entries(fields)) {
        if(field.closest('label').hidden) continue;
        values[k]=read(field.value,defs[k]);
      }
      const r=adultGate&&values.scope!=='yes'?val(B("المقارنة مش متاحة هنا","A reference comparison is not available here"),B("اسأل الطبيب عن المرجع المناسب لسنك أو لحالتك.","Ask a clinician which reference applies to your age or circumstances.")):tool.calc(values);
      r.share=id!=='fever'&&!(adultGate&&values.scope!=='yes');
      out.className='hh-result'+(r.level==='normal'?'':' hh-alert');
      out.append(item('h3',r.label),item('p',r.body)); if(r.note)out.append(item('p',r.note));
      const links=item('p',B("المرجع: ","Reference: "));
      [sources[id],...r.extra].forEach(([title,url],i)=>{if(i)links.append(' • ');links.append(ext(item('a'),title,url));});
      out.append(links);
      if(r.level==='emergency') {const row=item('div',undefined,'hh-links');const link=item('a',B("اتصل بالإسعاف في مصر: ١٢٣","Call an ambulance in Egypt: 123"),'hh-action');link.href='tel:123';row.append(link);out.append(row);}
      else whatsapp(out,r);
      out.hidden=false;out.focus();
    }catch(e){error.textContent=e instanceof Error?e.message:B("راجع البيانات المكتوبة.","Check the information you entered.");error.hidden=false;}
  });
  title.focus({preventScroll:true});panel.scrollIntoView({block:'start'});
}
for(const id of order){
  const b=item('button',tools[id].title); b.type='button'; b.dataset.tool=id;b.setAttribute('aria-expanded','false');b.setAttribute('aria-controls','hh-panel');b.addEventListener('click',()=>display(id));nav.append(b);
}
cleanup = () => {active='';panel.replaceChildren();panel.hidden=true;Array.from(nav.children).forEach(b=>b.setAttribute('aria-expanded','false'));};
banner.hidden=false;
}
render();
new MutationObserver(render).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
window.addEventListener('pagehide',()=>cleanup());
})();
