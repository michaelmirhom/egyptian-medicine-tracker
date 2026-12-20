'use strict';
(() => {
// CDC 2000 and 2022 extended BMI-for-age data, ages 144–239 completed months, by chart sex.
// Sources: CDC bmiagerev.csv and bmi-age-2022.csv. Columns are L, M, S, P5, P85, P95, sigma.
const cdcBMI=[[
[-2.447426113,17.81463359,0.131389042,14.97744768,21.02385969,24.22984982,5.310134],
[-2.436755595,17.86794729,0.131688579,15.01531973,21.09303687,24.31171774,5.335108],
[-2.426255887,17.92155332,0.131974905,15.05363215,21.1622004,24.39309562,5.359955],
[-2.415921689,17.97544299,0.132248138,15.09237707,21.23134038,24.47397382,5.384676],
[-2.405747619,18.02960765,0.132508403,15.13154651,21.30044717,24.55434332,5.40927],
[-2.395728233,18.08403868,0.132755834,15.17113234,21.36951141,24.63419572,5.433738],
[-2.385858029,18.1387275,0.132990575,15.2111263,21.43852405,24.71352325,5.45808],
[-2.376131459,18.19366555,0.133212776,15.25152001,21.5074763,24.79231881,5.482295],
[-2.366542942,18.24884431,0.133422595,15.29230496,21.57635964,24.87057587,5.506384],
[-2.357086871,18.3042553,0.133620197,15.33347251,21.64516586,24.9482886,5.530347],
[-2.347757625,18.35989003,0.133805756,15.37501389,21.71388701,25.02545175,5.554183],
[-2.338549576,18.41574009,0.133979452,15.41692023,21.78251541,25.10206075,5.577893],
[-2.3294571,18.47179706,0.13414147,15.4591825,21.85104367,25.17811163,5.601476],
[-2.320474586,18.52805255,0.134292005,15.50179159,21.91946467,25.25360108,5.624933],
[-2.311596446,18.5844982,0.134431256,15.54473823,21.98777156,25.32852641,5.648263],
[-2.302817124,18.64112567,0.134559427,15.58801305,22.05595776,25.4028856,5.671468],
[-2.294131107,18.69792663,0.134676731,15.63160658,22.12401698,25.47667722,5.694545],
[-2.285532933,18.75489278,0.134783385,15.67550919,22.19194317,25.54990054,5.717497],
[-2.277017201,18.81201584,0.134879611,15.71971118,22.25973057,25.62255542,5.740322],
[-2.268578584,18.86928753,0.134965637,15.7642027,22.32737368,25.6946424,5.76302],
[-2.260211837,18.92669959,0.135041695,15.80897382,22.39486727,25.76616263,5.785593],
[-2.251911809,18.98424378,0.135108024,15.85401448,22.46220636,25.83711794,5.808038],
[-2.243673453,19.04191185,0.135164867,15.89931451,22.52938625,25.90751079,5.830358],
[-2.235491842,19.09969557,0.135212469,15.94486363,22.5964025,25.97734428,5.852551],
[-2.227362173,19.15758672,0.135251083,15.99065148,22.66325092,26.04662217,5.874618],
[-2.21927979,19.21557707,0.135280963,16.03666757,22.7299276,26.11534887,5.896558],
[-2.211240187,19.27365839,0.135302371,16.0829013,22.79642886,26.18352944,5.918372],
[-2.203239029,19.33182247,0.135315568,16.129342,22.86275131,26.25116959,5.940059],
[-2.195272161,19.39006106,0.135320824,16.17597888,22.92889179,26.31827569,5.96162],
[-2.187335625,19.44836594,0.135318407,16.22280106,22.99484741,26.38485476,5.983055],
[-2.179425674,19.50672885,0.135308594,16.26979755,23.06061552,26.45091448,6.004363],
[-2.171538789,19.56514153,0.135291662,16.31695728,23.12619375,26.51646321,6.025545],
[-2.163671689,19.62359571,0.135267891,16.3642691,23.19157996,26.58150994,6.046601],
[-2.155821357,19.6820831,0.135237567,16.41172173,23.25677226,26.64606434,6.06753],
[-2.147985046,19.74059538,0.135200976,16.45930384,23.32176902,26.71013675,6.088333],
[-2.140160305,19.7991242,0.135158409,16.50700399,23.38656886,26.77373817,6.109009],
[-2.132344989,19.85766121,0.135110159,16.55481067,23.45117065,26.83688026,6.129559],
[-2.124537282,19.916198,0.135056522,16.60271228,23.5155735,26.89957537,6.149983],
[-2.116735712,19.97472615,0.134997797,16.65069714,23.57977678,26.96183652,6.17028],
[-2.108939167,20.03323719,0.134934285,16.69875348,23.6437801,27.02367739,6.190451],
[-2.10114692,20.09172262,0.134866291,16.74686947,23.70758332,27.08511234,6.210495],
[-2.093358637,20.15017387,0.134794121,16.79503318,23.77118654,27.14615643,6.230413],
[-2.085574403,20.20858236,0.134718085,16.84323264,23.83459013,27.20682538,6.250205],
[-2.077794735,20.26693944,0.134638494,16.89145577,23.89779468,27.2671356,6.26987],
[-2.070020599,20.32523642,0.134555663,16.93969043,23.96080104,27.32710417,6.289409],
[-2.062253431,20.38346455,0.13446991,16.98792443,24.02361032,27.38674888,6.308822],
[-2.054495145,20.44161501,0.134381553,17.03614547,24.08622386,27.4460882,6.328108],
[-2.046748156,20.49967894,0.134290916,17.08434122,24.14864327,27.50514126,6.347268],
[-2.039015385,20.5576474,0.134198323,17.13249925,24.21087038,27.56392793,6.366301],
[-2.031300282,20.6155114,0.134104101,17.18060709,24.2729073,27.62246873,6.385208],
[-2.023606828,20.67326189,0.134008581,17.22865219,24.33475639,27.68078489,6.403988],
[-2.015942013,20.73088905,0.133912066,17.27662259,24.39641931,27.73889854,6.422643],
[-2.008305745,20.7883851,0.133814954,17.32450423,24.4579009,27.79683185,6.44117],
[-2.000706389,20.84574003,0.133717552,17.37228509,24.51920324,27.85460837,6.459572],
[-1.993150137,20.90294449,0.1336202,17.41995236,24.58032971,27.91225209,6.477847],
[-1.985643741,20.95998909,0.133523244,17.46749315,24.64128395,27.96978771,6.495995],
[-1.97819451,21.01686433,0.133427032,17.51489451,24.70206989,28.02724061,6.514018],
[-1.970810308,21.07356067,0.133331914,17.56214342,24.76269168,28.08463689,6.531913],
[-1.96349954,21.1300685,0.133238245,17.60922679,24.82315378,28.1420033,6.549683],
[-1.956271141,21.18637813,0.133146383,17.65613146,24.88346091,28.19936732,6.567326],
[-1.949134561,21.24247982,0.13305669,17.70284417,24.94361805,28.25675709,6.584843],
[-1.942099744,21.29836376,0.132969531,17.74935161,25.00363048,28.31420146,6.602233],
[-1.935177101,21.35402009,0.132885274,17.79564039,25.06350375,28.37172995,6.619497],
[-1.92837748,21.40943891,0.132804292,17.84169701,25.1232437,28.42937274,6.636634],
[-1.921712136,21.46461026,0.132726962,17.8875079,25.18285645,28.48716074,6.653645],
[-1.915192685,21.51952414,0.132653664,17.9330594,25.24234842,28.54512548,6.67053],
[-1.908831065,21.57417053,0.132584784,17.97833773,25.30172632,28.60329919,6.687288],
[-1.902639482,21.62853937,0.132520711,18.02332903,25.36099716,28.66171476,6.70392],
[-1.896630358,21.68262062,0.132461838,18.06801933,25.42016826,28.72040572,6.720426],
[-1.890816268,21.73640419,0.132408563,18.11239453,25.47924723,28.77940629,6.736805],
[-1.885209876,21.78988003,0.132361289,18.15644042,25.538242,28.8387513,6.753058],
[-1.879823505,21.84303819,0.132320427,18.20014256,25.59716095,28.89847621,6.769184],
[-1.874670324,21.8958685,0.132286382,18.24348662,25.65601244,28.9586172,6.785184],
[-1.869760299,21.94836168,0.1322596,18.28645727,25.71480629,29.0192108,6.801058],
[-1.865113245,22.00050569,0.132240418,18.32904183,25.77354888,29.08029503,6.816805],
[-1.860734944,22.05229242,0.13222933,18.37122369,25.83225207,29.14190734,6.832426],
[-1.85663384,22.10371305,0.132226801,18.41298696,25.89092687,29.20408599,6.84792],
[-1.852827186,22.15475603,0.132233201,18.45431794,25.94958116,29.26687079,6.863288],
[-1.849323204,22.20541249,0.132248993,18.49520062,26.00822631,29.33030127,6.87853],
[-1.846131607,22.255673,0.132274625,18.53561932,26.06687321,29.39441777,6.893645],
[-1.843261294,22.30552831,0.132310549,18.57555819,26.1255331,29.45926122,6.908634],
[-1.840720248,22.3549693,0.132357221,18.61500111,26.18421759,29.52487306,6.923497],
[-1.83851544,22.40398706,0.132415103,18.65393178,26.24293861,29.59129532,6.938233],
[-1.83665586,22.45257182,0.132484631,18.69233437,26.30170723,29.65857091,6.952843],
[-1.835138046,22.50071778,0.132566359,18.73019025,26.36053932,29.72674204,6.967326],
[-1.833972004,22.54841437,0.132660699,18.7674838,26.41944523,29.79585303,6.981683],
[-1.833157751,22.59565422,0.132768153,18.80419732,26.47843912,29.86594782,6.995913],
[-1.83269562,22.64242956,0.132889211,18.84031318,26.53753478,29.93707103,7.010018],
[-1.832584342,22.68873292,0.133024368,18.87581348,26.59674639,30.00926778,7.023995],
[-1.832820974,22.73455713,0.133174129,18.91067999,26.65608851,30.08258369,7.037847],
[-1.833400825,22.7798953,0.133338999,18.9448942,26.71557609,30.15706484,7.051572],
[-1.834317405,22.82474087,0.133519496,18.97843726,26.77522448,30.23275779,7.06517],
[-1.83555752,22.86908912,0.133716192,19.0112887,26.83505132,30.30970901,7.078643],
[-1.837119466,22.91293151,0.133929525,19.04343134,26.89506944,30.387967,7.091988],
[-1.838987063,22.95626373,0.134160073,19.07484425,26.95529697,30.46757924,7.105208],
[-1.841146139,22.99908062,0.134408381,19.10550722,27.01575092,30.54859414,7.118301]
],
[
[-1.975521156,18.10148804,0.148361495,14.83262428,21.74262677,25.25564304,5.143765],
[-1.972024258,18.15461039,0.148635067,14.87072753,21.81386368,25.34556897,5.172483],
[-1.968864465,18.20773639,0.148893769,14.90913518,21.88480271,25.43498301,5.201186],
[-1.966037938,18.26085325,0.149137776,14.94783635,21.95543061,25.52387405,5.229873],
[-1.963540872,18.31394832,0.14936727,14.98681999,22.02573445,25.61223153,5.258545],
[-1.961369499,18.36700902,0.149582439,15.0260749,22.09570166,25.70004544,5.287202],
[-1.959520079,18.42002284,0.149783482,15.06558978,22.16531999,25.78730634,5.315844],
[-1.9579889,18.47297739,0.149970604,15.10535314,22.23457754,25.87400532,5.34447],
[-1.956772271,18.52586035,0.15014402,15.14535337,22.30346276,25.96013405,5.373081],
[-1.95586652,18.57865951,0.15030395,15.18557871,22.37196443,26.04568474,5.401677],
[-1.955267984,18.63136275,0.150450621,15.22601726,22.44007167,26.13065016,5.430258],
[-1.954973011,18.68395801,0.15058427,15.26665697,22.50777397,26.21502362,5.458823],
[-1.954977947,18.73643338,0.150705138,15.30748565,22.57506113,26.298799,5.487373],
[-1.955279136,18.788777,0.150813475,15.34849095,22.6419233,26.38197072,5.515908],
[-1.955872909,18.84097713,0.150909535,15.38966039,22.70835101,26.46453376,5.544427],
[-1.956755579,18.89302212,0.150993582,15.43098133,22.77433508,26.54648363,5.572931],
[-1.957923436,18.94490041,0.151065883,15.47244099,22.83986672,26.62781643,5.60142],
[-1.959372737,18.99660055,0.151126714,15.51402643,22.90493747,26.70852876,5.629894],
[-1.9610997,19.04811118,0.151176355,15.55572457,22.96953922,26.78861781,5.658352],
[-1.963100496,19.09942105,0.151215094,15.59752218,23.03366421,26.8680813,5.686795],
[-1.96537124,19.15051899,0.151243223,15.63940588,23.09730502,26.94691749,5.715223],
[-1.967907983,19.20139397,0.151261042,15.68136213,23.16045458,27.02512521,5.743636],
[-1.970706706,19.25203503,0.151268855,15.72337724,23.2231062,27.10270382,5.772033],
[-1.973763307,19.30243131,0.151266974,15.76543738,23.28525349,27.17965324,5.800415],
[-1.977073595,19.35257209,0.151255713,15.80752854,23.34689045,27.25597392,5.828781],
[-1.980633277,19.40244671,0.151235395,15.84963659,23.40801143,27.33166687,5.857133],
[-1.984437954,19.45204465,0.151206347,15.89174721,23.46861112,27.40673363,5.885469],
[-1.988483106,19.50135548,0.151168902,15.93384595,23.52868458,27.4811763,5.91379],
[-1.992764085,19.55036888,0.151123398,15.97591819,23.5882272,27.55499753,5.942095],
[-1.997276103,19.59907464,0.15107018,16.01794916,23.64723476,27.62820049,5.970386],
[-2.002014224,19.64746266,0.151009595,16.05992392,23.70570337,27.70078892,5.998661],
[-2.00697335,19.69552294,0.150942,16.10182739,23.76362952,27.77276709,6.02692],
[-2.012148213,19.7432456,0.150867753,16.14364432,23.82101004,27.84413981,6.055165],
[-2.017533363,19.79062086,0.150787221,16.1853593,23.87784214,27.91491246,6.083394],
[-2.023123159,19.83763907,0.150700774,16.22695676,23.93412338,27.98509093,6.111608],
[-2.028911755,19.88429066,0.150608788,16.26842096,23.98985168,28.05468167,6.139806],
[-2.034893091,19.9305662,0.150511645,16.30973602,24.04502533,28.12369169,6.16799],
[-2.041060881,19.97645636,0.150409731,16.35088587,24.09964299,28.19212851,6.196158],
[-2.047408604,20.02195192,0.15030344,16.3918543,24.15370368,28.26000023,6.224311],
[-2.05392949,20.06704377,0.150193169,16.43262492,24.20720678,28.32731547,6.252448],
[-2.060616513,20.11172291,0.150079322,16.47318119,24.26015204,28.3940834,6.28057],
[-2.067462375,20.15598047,0.149962308,16.5135064,24.3125396,28.46031375,6.308677],
[-2.074459502,20.19980767,0.14984254,16.55358366,24.36436993,28.52601678,6.336769],
[-2.081600029,20.24319586,0.149720441,16.59339594,24.41564391,28.59120331,6.364845],
[-2.088875793,20.28613648,0.149596434,16.63292602,24.46636278,28.6558847,6.392906],
[-2.096278323,20.32862109,0.149470953,16.67215653,24.51652812,28.72007286,6.420952],
[-2.103798828,20.37064138,0.149344433,16.71106993,24.56614194,28.78378025,6.448983],
[-2.111428194,20.41218911,0.149217319,16.74964852,24.61520657,28.84701989,6.476998],
[-2.119156972,20.45325617,0.14909006,16.78787442,24.66372475,28.90980533,6.504998],
[-2.126975375,20.49383457,0.14896311,16.82572959,24.71169957,28.97215071,6.532983],
[-2.134873266,20.5339164,0.148836931,16.86319583,24.75913451,29.03407069,6.560952],
[-2.142840157,20.57349387,0.148711989,16.90025476,24.80603342,29.0955805,6.588906],
[-2.150865204,20.61255929,0.148588757,16.93688787,24.85240053,29.15669594,6.616845],
[-2.158937201,20.65110506,0.148467715,16.97307644,24.89824041,29.21743336,6.644769],
[-2.167044578,20.6891237,0.148349348,17.00880162,24.94355805,29.27780966,6.672677],
[-2.175176987,20.72660728,0.14823412,17.04404492,24.98835785,29.33784232,6.70057],
[-2.183317362,20.76355011,0.148122614,17.07878553,25.03264836,29.39754939,6.728448],
[-2.191457792,20.79994337,0.148015249,17.11300574,25.07643282,29.45694948,6.756311],
[-2.199583649,20.83578051,0.147912564,17.14668547,25.11971866,29.51606178,6.784158],
[-2.207681525,20.87105449,0.147815078,17.17980508,25.16251271,29.57490604,6.81199],
[-2.215737645,20.90575839,0.147723315,17.21234472,25.20482218,29.63350259,6.839806],
[-2.223739902,20.93988477,0.147637768,17.24428517,25.24665348,29.69187236,6.867608],
[-2.231667995,20.97342858,0.147559083,17.27560407,25.28801794,29.75003682,6.895394],
[-2.239511942,21.00638171,0.147487716,17.30628297,25.32892108,29.80801808,6.923165],
[-2.247257081,21.0387374,0.14742421,17.33630159,25.3693713,29.8658388,6.95092],
[-2.254885145,21.07048996,0.147369174,17.36563825,25.40937929,29.92352223,6.978661],
[-2.26238209,21.10163241,0.147323144,17.39427286,25.44895346,29.98109225,7.006386],
[-2.269731517,21.13215845,0.147286698,17.42218439,25.48810377,30.03857329,7.034095],
[-2.276917229,21.16206171,0.147260415,17.44935184,25.52684029,30.09599042,7.06179],
[-2.283925442,21.1913351,0.147244828,17.47575509,25.56517184,30.15336926,7.089469],
[-2.290731442,21.21997472,0.147240683,17.50136974,25.603114,30.21073618,7.117133],
[-2.29732427,21.24797262,0.147248467,17.52617667,25.64067435,30.26811799,7.144781],
[-2.303687802,21.27532239,0.14726877,17.55015468,25.67786376,30.32554216,7.172415],
[-2.309799971,21.30201933,0.147302299,17.57328018,25.714697,30.38303689,7.200033],
[-2.315651874,21.32805489,0.147349514,17.59553468,25.75118107,30.44063073,7.227636],
[-2.32121731,21.35342563,0.147411215,17.61689275,25.7873338,30.49835324,7.255223],
[-2.326481911,21.37812462,0.147487979,17.63733356,25.82316611,30.55623433,7.282795],
[-2.331428139,21.40214589,0.147580453,17.6568349,25.85869115,30.61430463,7.310352],
[-2.336038473,21.42548351,0.147689289,17.67537444,25.89392241,30.67259539,7.337894],
[-2.34029545,21.44813156,0.14781515,17.69292976,25.92887369,30.73113849,7.36542],
[-2.344181703,21.47008412,0.147958706,17.70947829,25.96355908,30.78996648,7.392931],
[-2.34768,21.49133529,0.148120633,17.72499741,25.99799301,30.84911253,7.420427],
[-2.350773286,21.51187918,0.148301619,17.73946435,26.03219019,30.90861047,7.447908],
[-2.353444725,21.53170989,0.148502355,17.75285625,26.06616563,30.96849476,7.475373],
[-2.355677743,21.55082155,0.148723546,17.76515018,26.09993465,31.02880054,7.502823],
[-2.35745607,21.56920824,0.148965902,17.77632308,26.13351285,31.08956357,7.530258],
[-2.358763788,21.58686406,0.149230142,17.78635182,26.16691611,31.1508203,7.557677],
[-2.359585369,21.60378309,0.149516994,17.79521318,26.20016061,31.21260782,7.585081],
[-2.359905726,21.61995939,0.149827195,17.80288385,26.23326279,31.27496389,7.61247],
[-2.359710258,21.635387,0.150161492,17.80934044,26.26623937,31.33792691,7.639844],
[-2.358980464,21.65006126,0.150520734,17.81455755,26.29911039,31.40153631,7.667202],
[-2.357714508,21.6639727,0.150905439,17.81851675,26.33188509,31.46583097,7.694545],
[-2.355892424,21.67711736,0.151316531,17.82119134,26.36458581,31.53085181,7.721873],
[-2.353501353,21.68948935,0.151754808,17.82255737,26.39723077,31.59663995,7.749186],
[-2.350528726,21.70108288,0.152221086,17.8225906,26.42983873,31.66323724,7.776483],
[-2.346962247,21.71189225,0.152716206,17.82126653,26.4624291,31.73068625,7.803765]
]];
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
banner.querySelector('.hh-banner p:last-child').textContent=B('9 أدوات مجانية من صيدلية حربي','9 free tools from Harby Pharmacy');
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
  tsh: [B("MedlinePlus: تحليل هرمون TSH","MedlinePlus: TSH test"),'https://medlineplus.gov/lab-tests/tsh-thyroid-stimulating-hormone-test/'],
  tshRange: [B("الجمعية الأمريكية للغدة الدرقية: تفسير تحليل TSH","American Thyroid Association: Understanding TSH tests"),'https://www.thyroid.org/wp-content/uploads/patients/brochures/Hypothyroidism_web_booklet.pdf'],
  teenBMI: [B("CDC: مؤشر كتلة الجسم للأطفال والمراهقين","CDC: BMI categories for children and teens"),'https://www.cdc.gov/bmi/child-teen-calculator/bmi-categories.html'],
  teenBMIExtended: [B("CDC: حساب المئينات الأعلى لمؤشر كتلة الجسم","CDC: Extended BMI-for-age percentiles"),'https://cdc.gov/growthcharts/extended-bmi-data-files.htm'],
  teenLipids: [B("MedlinePlus: مراجع الدهون حسب السن","MedlinePlus: Cholesterol references by age"),'https://medlineplus.gov/cholesterollevelswhatyouneedtoknow.html'],
  teenTG: [B("NHLBI: مراجع دهون الدم للأطفال والمراهقين","NHLBI: Lipid references for children and adolescents"),'https://www.nhlbi.nih.gov/node/80308'],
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
  bmi:{ title:B("مؤشر كتلة الجسم","Body mass index (BMI)"), note:B("طريقة تفسير المؤشر بتختلف حسب السن. المؤشر تقدير عام ومش بيقيس دهون الجسم مباشرة.","BMI is interpreted differently by age. It is a screening measure and does not directly measure body fat."), fields:{height:N(B("الطول (سم)","Height (cm)"),80,260),weight:N(B("الوزن (كجم)","Weight (kg)"),15,450)}, calc({height,weight}){
    const x=weight/(height/100)**2;
    const c=x<18.5?B("أقل من النطاق المرجعي","Below the reference range"):x<25?B("في نطاق الوزن الصحي","In the healthy weight range"):x<30?B("زيادة وزن حسب المؤشر","In the overweight range"):B("في نطاق السمنة حسب المؤشر","In the obesity range");
    return val(B("مؤشر كتلة الجسم: ","BMI: ")+fmt(x,2),c,B("الرقم ما بيقولش كل حاجة عن صحتك. الأكل المتوازن والحركة المناسبة ليك عادات مفيدة. لو وزنك بيتغير من غير سبب أو عندك سؤال، راجع الطبيب.","BMI is only one measure of health. Balanced meals and physical activity suited to you can help. See a clinician if your weight is changing without an obvious cause or you have questions."));
  }},
  glucose:{title:B("قراءة السكر","Blood sugar"),note:B("الاختبار المخبري الصايم بيكون بعد ٨ ساعات على الأقل من غير أكل أو شرب غير المياه. جهاز البيت مش أداة تشخيص.","A fasting laboratory test is done after at least 8 hours with only water. A home meter cannot diagnose diabetes."),fields:{type:S(B("نوع القراءة","Reading type"),[['fasting',B("سكر صايم","Fasting glucose")],['random',B("سكر عشوائي / بعد وجبة عادية","Random glucose / after a regular meal")]]),x:N(B("السكر (مجم/دل)","Blood sugar (mg/dL)"),10,1000)},calc({type,x}){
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
  bp:{title:B("قراءة ضغط الدم","Blood pressure"),note:B("تصنيف الأرقام في الأداة دي من سن ٢٠ سنة، ومن غير حمل. اقعد مرتاح وخلي إيدك مسنودة وقت القياس. قراءة واحدة مش كفاية للتشخيص.","This tool classifies readings only for people age 20 or older who are not pregnant. Sit comfortably with your arm supported. One reading is not enough for a diagnosis."),fields:{sys:N(B("الرقم الكبير: الانقباضي (ملم زئبق)","Top number: systolic (mm Hg)"),40,300),dia:N(B("الرقم الصغير: الانبساطي (ملم زئبق)","Bottom number: diastolic (mm Hg)"),20,200)},calc({sys,dia}){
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
  lipids:{title:B("الكوليسترول والدهون","Cholesterol and lipids"),note:B("المقارنة بتختلف حسب السن. اتأكد من الوحدة في التقرير. لو هتدخل الدهون الثلاثية، استخدم نتيجة معمل صايم.","Reference values depend on age. Check the unit on your report. For triglycerides, use a fasting lab result."),fields:{kind:S(B("اختار التحليل","Choose a lab test"),[['total',B("الكوليسترول الكلّي","Total cholesterol")],['ldl',B("الكوليسترول الضار LDL","LDL cholesterol")],['tg',B("الدهون الثلاثية","Triglycerides")],['hdlM',B("الكوليسترول النافع HDL (رجل)","HDL cholesterol (men)")],['hdlF',B("الكوليسترول النافع HDL (امرأة)","HDL cholesterol (women)")]]),x:N(B("النتيجة (مجم/دل)","Result (mg/dL)"),1,2000)},calc({kind,x}){
    const meta={total:[B("الكوليسترول الكلّي","Total cholesterol"),200],ldl:[B("الكوليسترول الضار LDL","LDL cholesterol"),100],tg:[B("الدهون الثلاثية","Triglycerides"),150],hdlM:[B("الكوليسترول النافع HDL","HDL cholesterol"),40],hdlF:[B("الكوليسترول النافع HDL","HDL cholesterol"),50]}[kind];
    const [name,ref]=meta, h=kind.startsWith('hdl');
    const c=h?(x<ref?B("أقل من الحد المرجعي الأدنى ","Below the lower reference level of ")+fmt(ref):x>=60?B("في النطاق المفضّل: ٦٠ أو أكتر","In the preferred range: 60 or higher"):B("مش أقل من الحد المرجعي الأدنى ","Not below the lower reference level of ")+fmt(ref)+B("، و٦٠ أو أكتر مفضّل","; 60 or higher is preferred")):(x<ref?B("أقل من الحد المرجعي العام ","Below the general reference level of "):B("عند الحد المرجعي العام أو أكتر منه: ","At or above the general reference level of "))+fmt(ref);
    return val(name+': '+fmt(x)+B(" مجم/دل"," mg/dL"),c+B(" مجم/دل."," mg/dL."),B("القراءة ما تشخّصش حالة لوحدها. لو خارج النطاق، اعرض التحليل على طبيبك بدل ما تغيّر العلاج بنفسك.","One result is not a diagnosis. If it is outside the reference range, show your clinician instead of changing treatment yourself."));
  }},
  tsh:{title:B("تحليل الغدة الدرقية (TSH)","Thyroid test (TSH)"),note:B("المقارنة دي للتوعية للبالغين من سن ٢٠ من غير حمل. بنستخدم نطاق تقريبي من ٠٫٤ لـ٤٫٠ mIU/L. اعتمد على النطاق المكتوب في تقرير المعمل، لأنه ممكن يختلف حسب المعمل والسن، وبيختلف أثناء الحمل.","This educational comparison is for people age 20 or older who are not pregnant. It uses an approximate range of 0.4 to 4.0 mIU/L. Use the range on your lab report; ranges can vary by lab and age and differ in pregnancy."),fields:{x:N(B("نتيجة TSH (mIU/L أو µIU/mL)","TSH result (mIU/L or µIU/mL)"),0,1000)},calc({x}){
    const label=x<0.4?B("أقل من النطاق التقريبي","Below the approximate range"):x>4?B("أعلى من النطاق التقريبي","Above the approximate range"):B("داخل النطاق التقريبي","Within the approximate range");
    return val('TSH: '+fmt(x,3)+' mIU/L',label+'. '+B("النتيجة لوحدها ما تشخّصش حالة. قارنها بمرجع المعمل.","One result alone does not diagnose a condition. Compare it with your lab's reference range."),B("ما تبدأش أو توقف أو تغيّر علاج الغدة بناءً على الرقم ده.","Do not start, stop, or change thyroid medicine based on this number."),'normal',[sources.tshRange]);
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
const order=['bmi','glucose','bp','hb','lipids','due','fever','a1c','tsh'];
const referral=B("اسأل الصيدلي على واتساب أو راجع طبيبك المعالج.","Ask the pharmacist on WhatsApp or consult your treating doctor.");
const noWait=B("في حالة طارئة، اطلب مساعدة طبية فورًا وما تستناش واتساب.","In an emergency, get medical help right away. Don't wait for WhatsApp.");
const waBase='https://wa.me/201229801802';
const excludedGuidance = {
  tsh: [
    B("لو في حمل: مرجع TSH ممكن يختلف حسب مرحلة الحمل والمعمل. وري النتيجة للطبيب المتابع عشان يفسّرها حسب المرحلة وحالتك.","If you're pregnant: TSH reference ranges may differ by stage of pregnancy and by lab. Ask your maternity care team to interpret your result for your stage and situation."),
    B("من ١٢ لـ١٩ سنة: مرجع TSH ممكن يختلف حسب السن والمعمل. خُد تقرير المعمل لطبيبك عشان يفسّره حسب سنك.","Ages 12 to 19: TSH reference ranges may vary by age and lab. Bring your lab report to your clinician for interpretation for your age.")
  ],
  bmi: [
    B("لو في حمل: اسألي الطبيب المتابع عن زيادة الوزن المناسبة ليكي. التقييم بيعتمد على وزنك قبل الحمل.","If you're pregnant: Ask your maternity care team what weight gain is right for you. The assessment uses your pre-pregnancy weight."),
    B("لو أقل من ٢٠ سنة: مؤشر كتلة الجسم للأطفال والمراهقين بيتفسّر حسب السن والنوع. اسأل طبيبك عن التقييم المناسب.","If you're under 20: BMI for children and teens is interpreted by age and sex. Ask your clinician which assessment is right for you.")
  ],
  glucose: [
    B("لو في حمل: أهداف السكر ممكن تختلف. اسألي الطبيب المتابع عن الأرقام المناسبة ليكي وإمتى تقيسي.","If you're pregnant: Blood sugar targets may be different. Ask your maternity care team what targets apply to you and when to check."),
    B("لو أقل من ١٨ سنة: ما تعتمدش على مقارنة البالغين. اسأل طبيب أطفال عن معنى القراءة، وقوله القياس كان صايم ولا بعد الأكل.","If you're under 18: Don't use the adult comparison. Ask a pediatric clinician what your reading means, and tell them whether it was taken fasting or after eating.")
  ],
  bp: [
    B("لو في حمل: تفسير الضغط في الحمل مختلف. لو القراءة عالية أو مقلقاكي، كلمي الطبيب المتابع فورًا وما تستنيش رد واتساب.","If you're pregnant: Blood pressure is assessed differently in pregnancy. If the reading is high or worries you, contact your maternity care team right away instead of waiting for WhatsApp."),
    B("من ١٢ لـ١٩ سنة: الأداة دي مش بتصنّف ضغط المراهقين. وري القراءة لطبيبك، عشان يفسّرها بالمرجع المناسب لسنك وطريقة القياس.","Ages 12 to 19: This tool does not classify teen blood pressure. Show the reading to your clinician so they can interpret it using the right reference for your age and how it was measured.")
  ],
  lipids: [
    B("لو في حمل: الكوليسترول والدهون ممكن يتغيروا أثناء الحمل. وري التحليل للطبيب المتابع عشان يفسّره حسب حالتك.","If you're pregnant: Cholesterol and lipid levels can change during pregnancy. Ask your maternity care team to interpret the lab report for you."),
    B("لو أقل من ٢٠ سنة: مراجع الكوليسترول والدهون للصغار بتختلف عن مراجع البالغين. خُد تقرير المعمل لطبيبك عشان يفسّره حسب السن.","If you're under 20: Cholesterol and lipid references for younger people differ from adult references. Bring the lab report to your clinician so they can interpret it for your age.")
  ]
};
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
function showExcluded(container,id,scope){
  const box=item('div',undefined,'hh-result hh-alert hh-excluded');
  const attention = scope==='pregnant'?excludedGuidance[id][0]:scope==='teen'?excludedGuidance[id][1]:scope==='child'?
    B("لو السن أقل من ١٢ سنة: ما تستخدمش مقارنة البالغين. اسأل طبيب أطفال عن التقييم المناسب للسن.","For a child under 12: Don't use the adult comparison. Ask a pediatric clinician what assessment is right for their age."):
    B("لو مش متأكد، اسأل الطبيب عن المقارنة المناسبة لسنك أو لحالتك.","If you're not sure, ask a clinician which reference fits your age or situation.");
  box.append(item('h3',scope==='teen'?B("إرشاد مناسب للسن","Guidance for your age"):B("المقارنة دي مش مناسبة لحالتك","This comparison is not designed for your situation")),
    item('p',attention),
    item('p',B("دي إرشادات عامة، مش تشخيص.","This is general guidance, not a diagnosis.")+' '+noWait),
    item('p',referral,'hh-referral'));
  whatsapp(box);
  box.dataset.scope=scope;
  container.replaceChildren(box);
}
// Normal CDF (maximum absolute approximation error below 8e-8).
function normalCDF(z){
  const a=Math.abs(z), t=1/(1+0.2316419*a);
  const tail=Math.exp(-a*a/2)/Math.sqrt(2*Math.PI)*t*(0.319381530+t*(-0.356563782+t*(1.781477937+t*(-1.821255978+t*1.330274429))));
  return z<0?tail:1-tail;
}
const teenAgeFields={
  years:N(B("السن بالسنين الكاملة","Age in completed years"),12,19),
  months:N(B("عدد الشهور بعد آخر عيد ميلاد (من ٠ لـ١١)","Months since the last birthday (0 to 11)"),0,11),
  sex:S(B("الجنس لاختيار منحنى النمو","Sex for the growth chart"),[['male',B("ذكر","Male")],['female',B("أنثى","Female")]])
};
const teenTypes={
  glucose:S(B("نوع القراءة","Reading type"),[['lab',B("سكر صايم من المعمل","Fasting laboratory glucose")],['home',B("قياس بالبيت أو قراءة عشوائية / بعد الأكل","Home meter or random / after-meal reading")]]),
  lipids:S(B("اختار التحليل","Choose a lab test"),[['total',B("الكوليسترول الكلّي","Total cholesterol")],['ldl',B("الكوليسترول الضار LDL","LDL cholesterol")],['tg',B("الدهون الثلاثية","Triglycerides")],['hdl',B("الكوليسترول النافع HDL","HDL cholesterol")]])
};
function calculateTeen(id,values){
  if(id==='bmi'){
    const {height,weight,years,months,sex}=values;
    if(!Number.isInteger(years)||!Number.isInteger(months)) fail(B("اكتب السن بالسنين والشهور الكاملة، من غير كسور.","Enter whole numbers for years and months."));
    const x=weight/(height/100)**2;
    const [l,m,s,p5,p85,p95,sigma]=cdcBMI[sex==='male'?0:1][years*12+months-144];
    // CDC 2022 uses a half-normal extension starting at the 95th percentile.
    const z=Math.expm1(l*Math.log(x/m))/(l*s);
    const rank=x>=p95?90+10*normalCDF((x-p95)/sigma):Math.min(94.99,normalCDF(z)*100);
    const percentile=rank>=99.99?B("المئين ٩٩٫٩٩ أو أعلى","99.99th percentile or higher"):
      rank<1?B("أقل من المئين ١","Below the 1st percentile"):
      B("المئين التقريبي للسن والجنس: ","Approximate percentile for age and sex: ")+fmt(Math.floor(rank*100+1e-4)/100,2);
    const band=x>=p85?B("فوق نطاق الوزن الصحي في منحنى النمو","Above the healthy weight range on the growth chart"):
      x>=p5?B("في نطاق الوزن الصحي في منحنى النمو","In the healthy weight range on the growth chart"):
            B("أقل من نطاق الوزن الصحي في منحنى النمو","Below the healthy weight range on the growth chart");
    return val(B("مؤشر كتلة الجسم: ","BMI: ")+fmt(x,2),percentile+'. '+band+'.',B("المئين بيقارن المؤشر بمرجع لنفس السن والجنس. قراءة واحدة مش تشخيص؛ اسأل طبيبك عن القياس مع متابعة النمو.","A percentile compares BMI with a reference for the same age and sex. One reading is not a diagnosis; ask your clinician to interpret it alongside your growth over time."));
  }
  if(id==='lipids'){
    const {youthType:kind,x}=values;
    const range={total:[170,200],ldl:[110,130],tg:[90,130]}[kind];
    const status=kind==='hdl'?(x<40?'low':x<=45?'border':'ok'):(x>=range[1]?'high':x>=range[0]?'border':'ok');
    const label={ok:B("في النطاق المقبول للسن ده","In the acceptable range for this age"),border:B("قريب من الحد المرجعي للسن ده","In the borderline range for this age"),high:B("مرتفع حسب مرجع السن ده","High for this age reference"),low:B("منخفض حسب مرجع السن ده","Low for this age reference")}[status];
    return val(B("النتيجة: ","Result: ")+fmt(x)+B(" مجم/دل"," mg/dL"),label+'.',B("دي مقارنة لسن ١٢ لـ١٩ سنة، مش تشخيص. خُد تقرير المعمل لطبيبك عشان يفسّره مع باقي التحاليل وتاريخك الصحي.","This comparison is for ages 12 to 19, not a diagnosis. Bring the lab report to your clinician, who can interpret it with your other tests and health history."));
  }
  const {youthType:type,x}=values;
  const head=B("السكر: ","Blood sugar: ")+fmt(x)+B(" مجم/دل"," mg/dL");
  const redFlags=B("لو في ترجيع مستمر، صعوبة تنفس، ريحة نفس زي الفاكهة، أو إغماء، اطلب مساعدة طبية عاجلة فورًا. ما تستناش رد واتساب.","If there is persistent vomiting, trouble breathing, fruity-smelling breath, or fainting, get urgent medical help right away. Do not wait for WhatsApp.");
  if(x<70||x>=300){const r=tools.glucose.calc({type:'random',x}); if(x>=300)r.note=redFlags; return r;}
  if(type!=='lab') return val(head,x>=200?
    B("دي قراءة عالية وتحتاج مراجعة طبية، خصوصًا لو في عطش شديد أو تبول كتير أو نزول وزن من غير سبب. قياس البيت أو القراءة بعد الأكل مش تشخيص.","This reading is high and needs medical review, especially with strong thirst, frequent urination, or unexplained weight loss. A home or after-meal reading cannot diagnose diabetes."):
    B("مفيش نطاق تشخيصي موحّد للقراءة العشوائية أو بعد وجبة عادية. قراءة البيت ما تثبتش ولا تستبعد السكري. لو عندك أعراض أو القراءات بتتكرر، راجع الطبيب.","There is no single diagnostic range for a random or after-meal reading. A home reading cannot confirm or rule out diabetes. If you have symptoms or recurring concerns, see a clinician."),redFlags,x>=200?'urgent':'normal');
  return val(head,x<100?B("أقل من حد ١٠٠ في مقارنة السكر المخبري الصايم.","Below the fasting laboratory reference threshold of 100."):x<126?
    B("من ١٠٠ لأقل من ١٢٦: أعلى من النطاق المعتاد للسكر المخبري الصايم.","100 to below 126: above the usual range for fasting laboratory glucose."):
    B("١٢٦ أو أكتر: عند الحد المرجعي للسكر المخبري الصايم أو أعلى منه. راجع الطبيب للفحص التأكيدي.","126 or higher: at or above the fasting laboratory threshold. See a clinician for confirmatory testing."),
    B("دي مقارنة تعليمية، مش تشخيص. لو في أعراض، راجع الطبيب حتى لو الرقم أقل من الحد.","This is an educational comparison, not a diagnosis. If you have symptoms, see a clinician even if the reading is below the threshold.")+' '+redFlags,x>=126?'urgent':'normal');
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
  const adultGate=['bmi','glucose','bp','lipids','tsh'].includes(id);
  const teenCalculator=['bmi','glucose','lipids'].includes(id);
  const teenOnly=id==='bmi'?Object.keys(teenAgeFields):id==='lipids'||id==='glucose'?['youthType']:[];
  const adultOnly=id==='lipids'?['kind']:id==='glucose'?['type']:[];
  const defs=adultGate?{scope:S(B("اختار الحالة اللي تنطبق عليك","Choose what applies to you"),[
    ['yes',B("٢٠ سنة أو أكتر، من غير حمل","Age 20 or older, not pregnant")],
    ['teen',B("من ١٢ لـ١٩ سنة، من غير حمل","Age 12 to 19, not pregnant")],
    ['child',B("أقل من ١٢ سنة، من غير حمل","Under 12, not pregnant")],
    ['pregnant',B("في فترة حمل","Pregnant")],['unsure',B("مش متأكد","Not sure")]
  ]),...(id==='bmi'?teenAgeFields:teenTypes[id]?{youthType:teenTypes[id]}:{}),...tool.fields}:tool.fields;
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
  const guidance=item('div');guidance.setAttribute('role','status');guidance.setAttribute('aria-atomic','true');
  panel.append(form,guidance,error,out);
  const updateFields=()=>{
    if(adultGate){
      const selected=fields.scope.value;
      const eligible=selected==='yes'||(teenCalculator&&selected==='teen');
      const excluded=selected!==''&&!eligible;
      for(const [k,f] of Object.entries(fields)) if(k!=='scope'){
        const show=eligible&&!(selected==='yes'&&teenOnly.includes(k))&&!(selected==='teen'&&adultOnly.includes(k));
        f.closest('label').hidden=!show;f.disabled=!show;if(!show)f.value='';
      }
      calculate.hidden=!eligible;calculate.disabled=!eligible;
      if(excluded&&guidance.firstElementChild?.dataset.scope!==selected)showExcluded(guidance,id,selected);
      if(!excluded)guidance.replaceChildren();
    }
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
    if(adultGate&&calculate.disabled)return;
    try{
      const values={}; for(const [k,field] of Object.entries(fields)) {
        if(field.closest('label').hidden) continue;
        values[k]=read(field.value,defs[k]);
      }
      const youth=adultGate&&values.scope==='teen';
      const r=youth?calculateTeen(id,values):tool.calc(values);
      const signpost=r.level!=='emergency'&&((id==='glucose'&&(values.youthType==='home'||values.type==='random'))||(id==='hb'&&values.group==='other')||id==='tsh');
      r.share=id!=='fever'&&!youth&&!signpost;
      out.className='hh-result'+(r.level==='normal'?'':' hh-alert');
      out.append(item('h3',r.label),item('p',r.body)); if(r.note)out.append(item('p',r.note));
      const links=item('p',B("المرجع: ","Reference: "));
      const primary=youth&&id==='bmi'?[sources.teenBMI,sources.teenBMIExtended]:youth&&id==='lipids'?[sources.teenLipids,sources.teenTG]:[sources[id]];
      [...primary,...r.extra].forEach(([title,url],i)=>{if(i)links.append(' • ');links.append(ext(item('a'),title,url));});
      out.append(links);
      if(r.level==='emergency') {const row=item('div',undefined,'hh-links');const link=item('a',B("اتصل بالإسعاف في مصر: ١٢٣","Call an ambulance in Egypt: 123"),'hh-action');link.href='tel:123';row.append(link);out.append(row);}
      else {if(signpost)out.append(item('p',referral,'hh-referral'));whatsapp(out,r);}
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
